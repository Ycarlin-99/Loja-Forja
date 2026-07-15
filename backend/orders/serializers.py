from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers

from catalog.models import Product
from catalog.serializers import ProductListSerializer

from .models import Address, Cart, CartItem, Customer, Order, OrderItem


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    phone = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'first_name', 'last_name', 'phone']

    def create(self, validated_data):
        phone = validated_data.pop('phone', '')
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        Customer.objects.create(user=user, phone=phone)
        return user


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = [
            'id', 'recipient_name', 'zip_code', 'street', 'number',
            'complement', 'neighborhood', 'city', 'state', 'is_default',
        ]


class CartItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.filter(is_active=True), source='product', write_only=True
    )
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_id', 'quantity', 'subtotal']


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Cart
        fields = ['id', 'items', 'total']


class OrderItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'quantity', 'unit_price', 'subtotal']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    address = AddressSerializer(read_only=True)
    address_id = serializers.PrimaryKeyRelatedField(
        queryset=Address.objects.all(), source='address', write_only=True
    )

    class Meta:
        model = Order
        fields = [
            'id', 'status', 'total_amount', 'address', 'address_id',
            'items', 'created_at',
        ]
        read_only_fields = ['status', 'total_amount']

    def create(self, validated_data):
        request = self.context['request']
        customer = request.user.customer
        cart = getattr(request.user, 'cart', None)

        if not cart or not cart.items.exists():
            raise serializers.ValidationError('Carrinho vazio.')

        with transaction.atomic():
            order = Order.objects.create(
                customer=customer,
                address=validated_data['address'],
                total_amount=cart.total,
            )
            for item in cart.items.select_related('product'):
                if item.quantity > item.product.stock_quantity:
                    raise serializers.ValidationError(
                        f'Estoque insuficiente para {item.product.name}.'
                    )
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    unit_price=item.product.current_price,
                )
                item.product.stock_quantity -= item.quantity
                item.product.save(update_fields=['stock_quantity'])
            cart.items.all().delete()

        return order
