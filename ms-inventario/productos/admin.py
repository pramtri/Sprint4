from django.contrib import admin
from .models import Product, Warehouse

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('sku', 'name', 'tipo', 'precio', 'stock', 'warehouse')
    search_fields = ('sku', 'name', 'tipo')
    list_filter = ('tipo', 'warehouse')

admin.site.register(Warehouse)