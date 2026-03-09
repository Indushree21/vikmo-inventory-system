from django.contrib import admin

# Register your models here.

from django.contrib import admin
from .models import Product, Inventory, Dealer, Order, OrderItem

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['sku', 'name', 'price', 'created_at']
    search_fields = ['sku', 'name']
    list_filter = ['created_at']

@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ['product', 'quantity', 'last_updated']
    search_fields = ['product__sku', 'product__name']
    list_filter = ['last_updated']

@admin.register(Dealer)
class DealerAdmin(admin.ModelAdmin):
    list_display = ['dealer_code', 'business_name', 'email', 'phone', 'is_active']
    search_fields = ['dealer_code', 'business_name', 'email']
    list_filter = ['is_active', 'created_at']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'dealer', 'status', 'total_amount', 'created_at']
    search_fields = ['order_number', 'dealer__business_name']
    list_filter = ['status', 'created_at']

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'quantity', 'unit_price', 'line_total']
    search_fields = ['order__order_number', 'product__name']