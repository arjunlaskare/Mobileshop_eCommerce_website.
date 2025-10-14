from django.contrib import admin
from .models import Order
from .models import (
    Brand, Category, MobileProduct, Customer, CartItem,
    Order, Review, Cart, ContactMessage, Payment
)

# Register basic models
admin.site.register(MobileProduct)
# admin.site.register(Category)
admin.site.register(Customer)
admin.site.register(Review)
admin.site.register(Brand)




@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'subject',  'created_at')
    
    


# CartItem admin
@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'quantity')

# Cart admin
@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'quantity', 'added_at')

# Order admin
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'first_name', 'email', 'phone', 'amount', 'order_at', 'paid']
    list_filter = ['paid', 'order_at']
    search_fields = ['first_name', 'last_name', 'email', 'phone']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order_id", "payment_id", "amount_rupees", "status", "created_at")
    search_fields = ("order_id", "payment_id", "customer_email", "customer_phone")
    list_filter = ("status", "created_at")
    
    
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)