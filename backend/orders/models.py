from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from catalog.models import ProductVariant


class Customer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='customer',
        verbose_name='Conta de acesso',
    )
    phone = models.CharField(max_length=20, blank=True, verbose_name='Telefone')
    cpf = models.CharField(max_length=14, blank=True, verbose_name='CPF')

    class Meta:
        verbose_name = 'cliente'
        verbose_name_plural = 'clientes'

    def __str__(self):
        return self.user.get_username()


class Address(models.Model):
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name='addresses', verbose_name='Cliente',
    )
    recipient_name = models.CharField(max_length=150, verbose_name='Quem recebe')
    zip_code = models.CharField(max_length=9, verbose_name='CEP')
    street = models.CharField(max_length=200, verbose_name='Rua')
    number = models.CharField(max_length=20, verbose_name='Número')
    complement = models.CharField(max_length=100, blank=True, verbose_name='Complemento')
    neighborhood = models.CharField(max_length=100, verbose_name='Bairro')
    city = models.CharField(max_length=100, verbose_name='Cidade')
    state = models.CharField(max_length=2, verbose_name='Estado (UF)')
    is_default = models.BooleanField(default=False, verbose_name='Endereço principal')

    class Meta:
        verbose_name = 'endereço'
        verbose_name_plural = 'endereços'

    def __str__(self):
        return f'{self.street}, {self.number} - {self.city}/{self.state}'


class Cart(models.Model):
    # Carrinho de visitante (por session_key) nunca foi implementado: a
    # CartView exige login. O campo foi removido para o modelo nao prometer
    # algo que o codigo nao faz; volta junto com a funcionalidade, se vier.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart', null=True, blank=True,
        verbose_name='Cliente',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última alteração')

    class Meta:
        verbose_name = 'carrinho'
        verbose_name_plural = 'carrinhos'

    @property
    def items_total(self):
        return sum((item.subtotal for item in self.items.all()), Decimal('0.00'))

    @property
    def shipping_cost(self):
        # A regra do frete mora em um lugar so. Se a tela calculasse por conta
        # propria, o valor mostrado poderia divergir do cobrado no pedido.
        from . import shipping

        return shipping.calcular(self.items_total)

    @property
    def total(self):
        return self.items_total + self.shipping_cost

    @property
    def falta_para_frete_gratis(self):
        from . import shipping

        return shipping.faltam_para_frete_gratis(self.items_total)

    def __str__(self):
        return f'Carrinho #{self.pk}'


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart, on_delete=models.CASCADE, related_name='items', verbose_name='Carrinho',
    )
    # Aponta para a variacao, nao para o produto: e a variacao que tem preco e
    # estoque. Dois sabores do mesmo whey sao duas linhas distintas do carrinho.
    variant = models.ForeignKey(
        ProductVariant, on_delete=models.CASCADE, related_name='cart_items',
        verbose_name='Variação',
    )
    quantity = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)], verbose_name='Quantidade',
    )

    class Meta:
        unique_together = ['cart', 'variant']
        verbose_name = 'item do carrinho'
        verbose_name_plural = 'itens do carrinho'

    @property
    def subtotal(self):
        return self.variant.current_price * self.quantity

    def __str__(self):
        return f'{self.quantity}x {self.variant}'


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Aguardando pagamento'
        PAID = 'paid', 'Pago'
        PROCESSING = 'processing', 'Em separação'
        SHIPPED = 'shipped', 'Enviado'
        DELIVERED = 'delivered', 'Entregue'
        CANCELLED = 'cancelled', 'Cancelado'

    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name='orders', verbose_name='Cliente',
    )
    # Referencia ao endereco cadastrado, que pode sumir depois. A verdade do
    # pedido sao os campos shipping_* abaixo, copiados na hora da compra: se o
    # cliente editar ou apagar o endereco, o historico do pedido nao muda.
    address = models.ForeignKey(
        Address, on_delete=models.SET_NULL, related_name='orders', null=True, blank=True,
        verbose_name='Endereço cadastrado do cliente',
    )
    # Os rotulos nao repetem "de entrega" porque estes campos ficam juntos num
    # bloco chamado "Entrega" no formulario do pedido.
    shipping_recipient = models.CharField(max_length=150, blank=True, verbose_name='Quem recebe')
    shipping_zip_code = models.CharField(max_length=9, blank=True, verbose_name='CEP')
    shipping_street = models.CharField(max_length=200, blank=True, verbose_name='Rua')
    shipping_number = models.CharField(max_length=20, blank=True, verbose_name='Número')
    shipping_complement = models.CharField(max_length=100, blank=True, verbose_name='Complemento')
    shipping_neighborhood = models.CharField(max_length=100, blank=True, verbose_name='Bairro')
    shipping_city = models.CharField(max_length=100, blank=True, verbose_name='Cidade')
    shipping_state = models.CharField(max_length=2, blank=True, verbose_name='Estado (UF)')

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name='Situação',
    )
    items_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, verbose_name='Soma dos produtos',
    )
    shipping_cost = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, verbose_name='Frete',
    )
    total_amount = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name='Total cobrado',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Data do pedido')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última alteração')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'pedido'
        verbose_name_plural = 'pedidos'

    # Status em que o pedido ainda pode ser cancelado pelo proprio cliente.
    CANCELAVEIS = {Status.PENDING}

    @property
    def pode_cancelar(self):
        return self.status in self.CANCELAVEIS

    @property
    def endereco_formatado(self):
        if not self.shipping_street:
            return ''
        complemento = f' ({self.shipping_complement})' if self.shipping_complement else ''
        return (
            f'{self.shipping_street}, {self.shipping_number}{complemento} - '
            f'{self.shipping_neighborhood}, {self.shipping_city}/{self.shipping_state} - '
            f'CEP {self.shipping_zip_code}'
        )

    def copiar_endereco(self, address):
        """Congela o endereco no pedido, no momento da compra."""
        self.shipping_recipient = address.recipient_name
        self.shipping_zip_code = address.zip_code
        self.shipping_street = address.street
        self.shipping_number = address.number
        self.shipping_complement = address.complement
        self.shipping_neighborhood = address.neighborhood
        self.shipping_city = address.city
        self.shipping_state = address.state

    def cancelar(self):
        """Cancela e devolve o estoque reservado.

        O estoque baixa quando o pedido e criado. Sem devolver aqui, um pedido
        abandonado segura a unidade para sempre e o produto some da loja sem
        ninguem ter comprado.
        """
        from django.db import transaction

        if not self.pode_cancelar:
            raise ValueError(
                f'Pedido #{self.pk} esta como "{self.get_status_display()}" '
                'e nao pode mais ser cancelado.'
            )

        with transaction.atomic():
            pedido = Order.objects.select_for_update().get(pk=self.pk)
            if not pedido.pode_cancelar:
                raise ValueError('Este pedido acabou de mudar de situação. Recarregue a página.')

            for item in pedido.items.select_related('variant'):
                variacao = item.variant
                variacao.stock_quantity += item.quantity
                variacao.save(update_fields=['stock_quantity'])

            pedido.status = Order.Status.CANCELLED
            pedido.save(update_fields=['status', 'updated_at'])

        self.refresh_from_db()
        return self

    def __str__(self):
        return f'Pedido #{self.pk} - {self.customer}'


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items', verbose_name='Pedido',
    )
    variant = models.ForeignKey(
        ProductVariant, on_delete=models.PROTECT, related_name='order_items',
        verbose_name='Variação',
    )
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)], verbose_name='Quantidade',
    )
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name='Preço pago por unidade',
    )
    # Nome e variacao congelados no momento da compra. Sem isto, renomear ou
    # remover um sabor reescreveria o historico de quem ja comprou. Os rotulos
    # dizem "na compra" para o lojista nao achar que editar aqui muda o catalogo.
    product_name = models.CharField(
        max_length=200, blank=True, verbose_name='Produto (nome na compra)',
    )
    variant_label = models.CharField(
        max_length=120, blank=True, verbose_name='Variação (nome na compra)',
    )

    class Meta:
        verbose_name = 'item do pedido'
        verbose_name_plural = 'itens do pedido'

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f'{self.quantity}x {self.product_name or self.variant}'
