from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers

from catalog.models import ProductVariant
from core.precos import resumo as resumo_de_preco

from . import shipping
from .models import Address, Cart, CartItem, Customer, Order, OrderItem
from .validators import limpar_cpf, validar_cpf


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    phone = serializers.CharField(write_only=True, required=False, allow_blank=True)
    # O CPF e necessario para a cobranca no Mercado Pago. Opcional no cadastro
    # para nao travar quem so quer navegar, mas validado quando preenchido.
    cpf = serializers.CharField(
        write_only=True, required=False, allow_blank=True, validators=[validar_cpf]
    )
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'password',
            'first_name', 'last_name', 'phone', 'cpf',
        ]

    def validate_email(self, valor):
        if User.objects.filter(email__iexact=valor).exists():
            raise serializers.ValidationError('Já existe uma conta com este e-mail.')
        return valor

    def create(self, validated_data):
        phone = validated_data.pop('phone', '')
        cpf = limpar_cpf(validated_data.pop('cpf', ''))
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        Customer.objects.create(user=user, phone=phone, cpf=cpf)
        return user


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = [
            'id', 'recipient_name', 'zip_code', 'street', 'number',
            'complement', 'neighborhood', 'city', 'state', 'is_default',
        ]


class CartVariantSerializer(serializers.ModelSerializer):
    """A variacao como o carrinho precisa ver: com o nome do produto junto.

    Sozinha, a variacao diria apenas 'Chocolate · 900g', sem dizer de que
    produto, entao os campos do produto sobem para ca.
    """

    product_name = serializers.CharField(source='product.name', read_only=True)
    product_slug = serializers.CharField(source='product.slug', read_only=True)
    brand = serializers.CharField(source='product.brand.name', read_only=True)
    current_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    label = serializers.CharField(read_only=True)
    image = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = [
            'id', 'product_name', 'product_slug', 'brand', 'flavor',
            'weight_grams', 'label', 'price', 'promotional_price',
            'current_price', 'stock_quantity', 'in_stock', 'image',
        ]

    def get_image(self, obj):
        imagem = obj.images.first() or obj.product.images.first()
        if not imagem:
            return None
        request = self.context.get('request')
        url = imagem.image.url
        return request.build_absolute_uri(url) if request else url


class CartItemSerializer(serializers.ModelSerializer):
    variant = CartVariantSerializer(read_only=True)
    variant_id = serializers.PrimaryKeyRelatedField(
        queryset=ProductVariant.objects.filter(is_active=True, product__is_active=True),
        source='variant',
        write_only=True,
    )
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ['id', 'variant', 'variant_id', 'quantity', 'subtotal']


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    items_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    shipping_cost = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    falta_para_frete_gratis = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True, allow_null=True
    )
    # Preço à vista e parcelamento do total, pela mesma conta da vitrine: quem
    # viu "10% no Pix" no produto espera ver o mesmo desconto no fechamento.
    preco = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = [
            'id', 'items', 'items_total', 'shipping_cost', 'total',
            'falta_para_frete_gratis', 'preco',
        ]

    def get_preco(self, obj):
        return resumo_de_preco(obj.total)


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    # product_name e variant_label sao os valores congelados na compra, nao uma
    # leitura do catalogo atual: o pedido antigo nao muda se o produto mudar.
    product_slug = serializers.CharField(source='variant.product.slug', read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            'id', 'product_name', 'variant_label', 'product_slug',
            'quantity', 'unit_price', 'subtotal',
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    address_id = serializers.PrimaryKeyRelatedField(
        queryset=Address.objects.all(), source='address', write_only=True
    )
    # O endereco exibido vem do que foi congelado no pedido, nao do cadastro
    # atual do cliente.
    endereco = serializers.CharField(source='endereco_formatado', read_only=True)
    destinatario = serializers.CharField(source='shipping_recipient', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    pode_cancelar = serializers.BooleanField(read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'status', 'status_label', 'items_amount', 'shipping_cost',
            'total_amount', 'endereco', 'destinatario', 'address_id',
            'items', 'pode_cancelar', 'created_at',
        ]
        read_only_fields = ['status', 'items_amount', 'shipping_cost', 'total_amount']

    def create(self, validated_data):
        request = self.context['request']
        customer = request.user.customer
        cart = getattr(request.user, 'cart', None)

        if not cart or not cart.items.exists():
            raise serializers.ValidationError('Carrinho vazio.')

        endereco = validated_data['address']
        if endereco.customer_id != customer.id:
            raise serializers.ValidationError('Endereço não pertence a esta conta.')

        with transaction.atomic():
            itens = list(
                cart.items.select_related('variant__product')
                # Trava as linhas de estoque ate o fim da transacao: sem isso,
                # duas compras simultaneas da ultima unidade passariam as duas.
                .select_for_update(of=('variant',))
            )

            subtotal = sum(item.subtotal for item in itens)
            frete = shipping.calcular(subtotal)

            order = Order(
                customer=customer,
                address=endereco,
                items_amount=subtotal,
                shipping_cost=frete,
                total_amount=subtotal + frete,
            )
            # Congela o endereco: editar ou apagar o cadastrado depois nao
            # reescreve para onde este pedido foi enviado.
            order.copiar_endereco(endereco)
            order.save()

            for item in itens:
                variacao = item.variant
                if item.quantity > variacao.stock_quantity:
                    raise serializers.ValidationError(
                        f'Estoque insuficiente para {variacao.product.name} ({variacao.label}).'
                    )
                OrderItem.objects.create(
                    order=order,
                    variant=variacao,
                    quantity=item.quantity,
                    unit_price=variacao.current_price,
                    product_name=variacao.product.name,
                    variant_label=variacao.label,
                )
                variacao.stock_quantity -= item.quantity
                variacao.save(update_fields=['stock_quantity'])

            cart.items.all().delete()

        return order
