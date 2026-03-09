from rest_framework import serializers
from .models import Product, Inventory, Dealer, Order, OrderItem

class ProductSerializer(serializers.ModelSerializer):
    available_stock = serializers.IntegerField(source='inventory.quantity', read_only=True)
    
    class Meta:
        model = Product
        fields = ['id', 'sku', 'name', 'description', 'price', 'available_stock', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero")
        return value

class InventorySerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    
    class Meta:
        model = Inventory
        fields = ['id', 'product', 'product_sku', 'product_name', 'quantity', 'last_updated', 'updated_by']
        read_only_fields = ['id', 'last_updated']

    def validate_quantity(self, value):
        if value < 0:
            raise serializers.ValidationError("Quantity cannot be negative")
        return value

class DealerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dealer
        fields = ['id', 'dealer_code', 'business_name', 'contact_person', 'email', 
                 'phone', 'address', 'gst_number', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'product_sku', 'quantity', 'unit_price', 'line_total']
        read_only_fields = ['id', 'line_total']

    def validate(self, data):
        if data.get('quantity', 0) <= 0:
            raise serializers.ValidationError({"quantity": "Quantity must be greater than zero"})
        if data.get('unit_price', 0) <= 0:
            raise serializers.ValidationError({"unit_price": "Unit price must be greater than zero"})
        return data

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    dealer_name = serializers.CharField(source='dealer.business_name', read_only=True)
    dealer_code = serializers.CharField(source='dealer.dealer_code', read_only=True)
    
    class Meta:
        model = Order
        fields = ['id', 'order_number', 'dealer', 'dealer_name', 'dealer_code', 
                 'status', 'total_amount', 'notes', 'items', 'created_at', 'updated_at']
        read_only_fields = ['id', 'order_number', 'total_amount', 'created_at', 'updated_at']

class OrderCreateUpdateSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    
    class Meta:
        model = Order
        fields = ['id', 'dealer', 'status', 'notes', 'items']
        read_only_fields = ['id']

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        order = Order.objects.create(**validated_data)
        
        for item_data in items_data:
            product = item_data['product']
            item_data['unit_price'] = product.price
            OrderItem.objects.create(order=order, **item_data)
        
        order.total_amount = sum(item.line_total for item in order.items.all())
        order.save()
        return order

    def update(self, instance, validated_data):
        if instance.status != 'DRAFT':
            raise serializers.ValidationError("Only draft orders can be modified")
        
        items_data = validated_data.pop('items', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if items_data is not None:
            instance.items.all().delete()
            for item_data in items_data:
                product = item_data['product']
                item_data['unit_price'] = product.price
                OrderItem.objects.create(order=instance, **item_data)
            
            instance.total_amount = sum(item.line_total for item in instance.items.all())
            instance.save()
        
        return instance