"""Calculo do frete.

ATENCAO: os valores abaixo sao PLACEHOLDERS. A loja ainda nao tem uma regra de
frete real nem integracao com transportadora. Ajuste SHIPPING_FLAT_RATE e
SHIPPING_FREE_ABOVE no .env com os numeros que voce for praticar antes de
mostrar o site para alguem.

A regra implementada e a mais simples que existe numa loja de verdade: um valor
fixo, gratis acima de um subtotal. Quando houver integracao (Correios, Melhor
Envio, transportadora propria), troque calcular() mantendo a mesma assinatura.
"""
from decimal import Decimal

from django.conf import settings


def calcular(subtotal):
    """Frete para um subtotal de itens. Devolve Decimal com 2 casas."""
    if subtotal <= 0:
        return Decimal('0.00')

    livre_acima = Decimal(str(settings.SHIPPING_FREE_ABOVE))
    if livre_acima > 0 and subtotal >= livre_acima:
        return Decimal('0.00')

    return Decimal(str(settings.SHIPPING_FLAT_RATE)).quantize(Decimal('0.01'))


def faltam_para_frete_gratis(subtotal):
    """Quanto falta para o frete sair de graca, ou None se nao se aplica."""
    livre_acima = Decimal(str(settings.SHIPPING_FREE_ABOVE))
    if livre_acima <= 0 or subtotal >= livre_acima:
        return None
    return (livre_acima - subtotal).quantize(Decimal('0.01'))
