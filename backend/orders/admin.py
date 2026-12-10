from django.contrib import admin

from .models import Address, Cart, CartItem, Customer, Order, OrderItem


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'cpf']
    search_fields = ['user__username', 'user__email', 'cpf']


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ['recipient_name', 'city', 'state', 'customer', 'is_default']
    list_filter = ['state']
    search_fields = ['recipient_name', 'customer__user__username']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['variant', 'product_name', 'variant_label', 'quantity', 'unit_price']
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'customer', 'status', 'total_amount', 'created_at']
    list_filter = ['status', 'created_at']
    list_editable = ['status']
    search_fields = ['customer__user__username', 'id']
    inlines = [OrderItemInline]
    # Os tres valores sao calculados no fechamento do pedido. Deixar "Soma dos
    # produtos" e "Frete" editaveis prometia um acerto que nao acontece: o
    # total nao e recalculado, entao a tela passaria a mostrar uma conta que
    # nao fecha com o que foi cobrado de verdade.
    readonly_fields = ['items_amount', 'shipping_cost', 'total_amount', 'created_at', 'updated_at']

    fieldsets = [
        ('O pedido', {'fields': ['customer', 'status']}),
        ('Entrega', {
            'fields': [
                'shipping_recipient', 'shipping_zip_code', 'shipping_street',
                'shipping_number', 'shipping_complement', 'shipping_neighborhood',
                'shipping_city', 'shipping_state',
            ],
            'description': (
                'Copiado do endereço do cliente no momento da compra. Corrigir aqui '
                'muda só a entrega deste pedido, não o cadastro do cliente.'
            ),
        }),
        ('Valores', {'fields': ['items_amount', 'shipping_cost', 'total_amount']}),
        ('Endereço de origem e datas', {
            'classes': ['collapse'],
            'fields': ['address', 'created_at', 'updated_at'],
        }),
    ]


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'updated_at']
    inlines = [CartItemInline]
