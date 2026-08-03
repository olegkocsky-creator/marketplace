from django.contrib import admin
from .models import (Category, Brand, Product, Review, Favorite,
                     CartItem, PromoCode, Order, OrderItem)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'old_price', 'category', 'brand', 'stock')
    list_filter = ('category', 'brand')
    search_fields = ('name',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'status', 'total', 'paid', 'created')
    list_filter = ('status', 'paid')
    inlines = [OrderItemInline]


admin.site.register(Category)
admin.site.register(Brand)
admin.site.register(Review)
admin.site.register(Favorite)
admin.site.register(CartItem)
admin.site.register(PromoCode)
