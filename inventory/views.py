from rest_framework import generics, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.db import transaction
from .models import Product, Inventory, Dealer, Order, OrderItem
from .serializers import (
    ProductSerializer, InventorySerializer, DealerSerializer,
    OrderSerializer, OrderCreateUpdateSerializer
)

class ProductListCreateView(generics.ListCreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

class DealerListCreateView(generics.ListCreateAPIView):
    queryset = Dealer.objects.all()
    serializer_class = DealerSerializer

class DealerDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Dealer.objects.all()
    serializer_class = DealerSerializer

class InventoryListView(generics.ListAPIView):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer

class InventoryUpdateView(generics.UpdateAPIView):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer
    lookup_field = 'product_id'

class OrderListCreateView(generics.ListCreateAPIView):
    queryset = Order.objects.all()
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return OrderCreateUpdateSerializer
        return OrderSerializer

class OrderDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Order.objects.all()
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return OrderCreateUpdateSerializer
        return OrderSerializer

@api_view(['POST'])
def confirm_order(request, pk):
    try:
        order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)
    
    if order.status != 'DRAFT':
        return Response({'error': f'Cannot confirm order with status {order.status}'}, status=400)
    
    errors = []
    with transaction.atomic():
        for item in order.items.all():
            inventory = Inventory.objects.select_for_update().get(product=item.product)
            if inventory.quantity < item.quantity:
                errors.append({
                    'product': item.product.name,
                    'available': inventory.quantity,
                    'requested': item.quantity
                })
        
        if errors:
            return Response({'error': 'Insufficient stock', 'details': errors}, status=400)
        
        for item in order.items.all():
            inventory = Inventory.objects.get(product=item.product)
            inventory.quantity -= item.quantity
            inventory.save()
        
        order.status = 'CONFIRMED'
        order.save()
    
    serializer = OrderSerializer(order)
    return Response(serializer.data)

@api_view(['POST'])
def deliver_order(request, pk):
    try:
        order = Order.objects.get(pk=pk)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)
    
    if order.status != 'CONFIRMED':
        return Response({'error': f'Cannot deliver order with status {order.status}'}, status=400)
    
    order.status = 'DELIVERED'
    order.save()
    
    serializer = OrderSerializer(order)
    return Response(serializer.data)