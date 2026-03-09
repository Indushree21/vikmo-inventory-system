from django.db import models

# Create your models here.
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
import datetime

# Create your models here.

class Product(models.Model):
    """
    Product catalog information
    """
    sku = models.CharField(
        max_length=50, 
        unique=True,
        help_text="Stock Keeping Unit - unique product identifier"
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Selling price of the product"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sku']),
            models.Index(fields=['name']),
        ]

    def __str__(self):
        return f"{self.sku} - {self.name}"


class Inventory(models.Model):
    """
    Track stock levels for each product
    """
    product = models.OneToOneField(
        Product, 
        on_delete=models.PROTECT,  # Prevent deletion if inventory exists
        related_name='inventory',
        help_text="Product this inventory belongs to"
    )
    quantity = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Current available quantity in stock"
    )
    last_updated = models.DateTimeField(auto_now=True)
    updated_by = models.CharField(
        max_length=100, 
        blank=True, 
        null=True,
        help_text="User who last updated inventory (for audit trail)"
    )

    class Meta:
        verbose_name_plural = "Inventories"
        indexes = [
            models.Index(fields=['product']),
        ]

    def __str__(self):
        return f"{self.product.name} - Stock: {self.quantity}"


class Dealer(models.Model):
    """
    Store dealer/customer information
    """
    dealer_code = models.CharField(
        max_length=20, 
        unique=True,
        help_text="Unique dealer identification code"
    )
    business_name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    address = models.TextField()
    gst_number = models.CharField(
        max_length=15, 
        blank=True, 
        help_text="GST registration number (if applicable)"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['business_name']
        indexes = [
            models.Index(fields=['dealer_code']),
            models.Index(fields=['email']),
        ]

    def __str__(self):
        return f"{self.dealer_code} - {self.business_name}"


class Order(models.Model):
    """
    Track orders placed by dealers
    """
    class StatusChoices(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        DELIVERED = 'DELIVERED', 'Delivered'

    order_number = models.CharField(
        max_length=20, 
        unique=True,
        help_text="Auto-generated unique order number (e.g., ORD-20240306-0001)"
    )
    dealer = models.ForeignKey(
        Dealer, 
        on_delete=models.PROTECT,  # Don't delete orders if dealer is deleted
        related_name='orders'
    )
    status = models.CharField(
        max_length=20,
        choices=StatusChoices.choices,
        default=StatusChoices.DRAFT
    )
    total_amount = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        help_text="Total order amount (sum of all line items)"
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order_number']),
            models.Index(fields=['status']),
            models.Index(fields=['dealer']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.order_number} - {self.dealer.business_name} - {self.status}"

    def save(self, *args, **kwargs):
        # Auto-generate order number if not set
        if not self.order_number:
            today = timezone.now()
            date_str = today.strftime('%Y%m%d')
            
            # Get today's orders count to generate sequence
            last_order = Order.objects.filter(
                order_number__startswith=f"ORD-{date_str}"
            ).order_by('order_number').last()
            
            if last_order:
                last_sequence = int(last_order.order_number.split('-')[-1])
                new_sequence = last_sequence + 1
            else:
                new_sequence = 1
            
            self.order_number = f"ORD-{date_str}-{new_sequence:04d}"
        
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    """
    Individual line items within an order
    """
    order = models.ForeignKey(
        Order, 
        on_delete=models.CASCADE,  # If order is deleted, delete its items
        related_name='items'
    )
    product = models.ForeignKey(
        Product, 
        on_delete=models.PROTECT,  # Don't delete product if it's in an order
        related_name='order_items'
    )
    quantity = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Quantity ordered"
    )
    unit_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Price at the time of ordering (preserved even if product price changes)"
    )
    line_total = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        help_text="quantity * unit_price (auto-calculated)"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['order', 'product']  # Prevent duplicate products in same order
        indexes = [
            models.Index(fields=['order', 'product']),
        ]

    def __str__(self):
        return f"{self.order.order_number} - {self.product.name} x {self.quantity}"

    def save(self, *args, **kwargs):
        # Auto-calculate line total
        self.line_total = self.quantity * self.unit_price
        super().save(*args, **kwargs)