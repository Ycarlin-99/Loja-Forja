from django.db import models

from orders.models import Order


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pendente'
        APPROVED = 'approved', 'Aprovado'
        REJECTED = 'rejected', 'Rejeitado'
        CANCELLED = 'cancelled', 'Cancelado'

    order = models.OneToOneField(
        Order, on_delete=models.CASCADE, related_name='payment', verbose_name='Pedido',
    )
    provider = models.CharField(
        max_length=30, default='mercadopago', verbose_name='Meio de cobrança',
    )
    # Os dois identificadores abaixo sao do provedor, para rastrear a cobranca
    # no painel dele. O rotulo diz isso para ninguem procurar esse numero aqui.
    preference_id = models.CharField(
        max_length=100, blank=True, verbose_name='Código da cobrança no provedor',
    )
    external_payment_id = models.CharField(
        max_length=100, blank=True, verbose_name='Código do pagamento no provedor',
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name='Situação',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Valor')
    raw_response = models.JSONField(
        blank=True, null=True, verbose_name='Resposta técnica do provedor',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última alteração')

    class Meta:
        verbose_name = 'pagamento'
        verbose_name_plural = 'pagamentos'

    def __str__(self):
        # get_status_display, nao self.status: o campo guarda "pending", e era
        # isso que aparecia no painel em vez de "Pendente".
        return f'Pagamento #{self.pk} - Pedido #{self.order_id} - {self.get_status_display()}'
