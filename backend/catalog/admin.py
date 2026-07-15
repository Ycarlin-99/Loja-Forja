from django.contrib import admin

from .models import Brand, Category, Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category', 'brand', 'product_type', 'current_price',
        'stock_quantity', 'in_stock', 'is_active',
    ]
    list_filter = ['category', 'brand', 'product_type', 'is_active']
    search_fields = ['name', 'flavor', 'brand__name']
    list_editable = ['is_active']
    prepopulated_fields = {'slug': ('name', 'flavor')}
    inlines = [ProductImageInline]

    @admin.display(boolean=True, description='Em estoque')
    def in_stock(self, obj):
        return obj.in_stock

    @admin.display(description='Preço atual')
    def current_price(self, obj):
        return f'R$ {obj.current_price:.2f}'
