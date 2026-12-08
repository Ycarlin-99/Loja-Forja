from django.contrib import admin

from .models import (
    Brand,
    Category,
    NutritionFact,
    Product,
    ProductHighlight,
    ProductImage,
    ProductQuestion,
    ProductVariant,
)


class NutritionFactInline(admin.TabularInline):
    model = NutritionFact
    extra = 3
    fields = ['position', 'name', 'amount', 'daily_value']


class ProductHighlightInline(admin.TabularInline):
    model = ProductHighlight
    extra = 3
    fields = ['position', 'title', 'text']


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ['flavor', 'weight_grams', 'price', 'promotional_price',
              'stock_quantity', 'is_active', 'position']


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'variant', 'is_primary', 'order']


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
        'name', 'category', 'brand', 'product_type', 'faixa_de_preco',
        'variacoes', 'em_estoque', 'is_active',
    ]
    list_filter = ['category', 'brand', 'product_type', 'is_active']
    search_fields = ['name', 'variants__flavor', 'brand__name']
    list_editable = ['is_active']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [
        ProductVariantInline, ProductHighlightInline,
        NutritionFactInline, ProductImageInline,
    ]

    fieldsets = [
        (None, {
            'fields': ['name', 'slug', 'category', 'brand', 'product_type',
                       'description', 'is_active'],
        }),
        ('Informações do rótulo', {
            'fields': ['serving_size', 'serving_grams', 'usage_instructions',
                       'ingredients', 'allergens', 'warnings',
                       'storage_instructions', 'age_group'],
            'description': 'Aparecem nas abas da página do produto.',
        }),
    ]

    def get_queryset(self, request):
        # As colunas abaixo leem todas as variacoes de cada linha: sem o
        # prefetch a lista do admin faria uma consulta por produto.
        return super().get_queryset(request).prefetch_related('variants')

    @admin.display(boolean=True, description='Em estoque')
    def em_estoque(self, obj):
        return obj.in_stock

    @admin.display(description='Preço')
    def faixa_de_preco(self, obj):
        if obj.current_price is None:
            return '—'
        if obj.has_price_range:
            return f'R$ {obj.current_price:.2f} a R$ {obj.max_price:.2f}'
        return f'R$ {obj.current_price:.2f}'

    @admin.display(description='Variações')
    def variacoes(self, obj):
        return obj.variant_count


@admin.register(ProductQuestion)
class ProductQuestionAdmin(admin.ModelAdmin):
    """Caixa de entrada das perguntas. Abre nas pendentes, que é o trabalho."""

    list_display = ['product', 'autor', 'resumo', 'respondida', 'created_at']
    list_filter = ['answered_at', 'product__category']
    search_fields = ['question', 'answer', 'product__name', 'user__username']
    readonly_fields = ['product', 'user', 'question', 'created_at', 'answered_at']
    fields = ['product', 'user', 'question', 'created_at', 'answer', 'answered_at']
    ordering = ['answered_at', '-created_at']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product', 'user')

    @admin.display(description='Quem perguntou')
    def autor(self, obj):
        return obj.author_name

    @admin.display(description='Pergunta')
    def resumo(self, obj):
        texto = obj.question.strip()
        return texto if len(texto) <= 70 else f'{texto[:70]}…'

    @admin.display(boolean=True, description='Respondida')
    def respondida(self, obj):
        return obj.is_answered


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ['product', 'label', 'price', 'promotional_price', 'stock_quantity', 'is_active']
    list_filter = ['is_active', 'product__category', 'product__brand']
    search_fields = ['product__name', 'flavor']
    list_editable = ['price', 'promotional_price', 'stock_quantity', 'is_active']
