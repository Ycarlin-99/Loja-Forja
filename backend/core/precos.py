"""Preco a vista e parcelamento: como loja brasileira mostra preco.

Nenhuma loja daqui anuncia um numero so. Anuncia tres: o preco cheio riscado,
o preco a vista (Pix ou boleto, com desconto) e o parcelado ("6x de R$ 12,95
sem juros"). Quem compara precos compara esses tres, nao o valor cru.

ATENCAO: o desconto e o numero de parcelas sao PLACEHOLDERS. Dar 10% no Pix e
parcelar em 6x sem juros custa dinheiro da loja - o desconto sai da margem e o
parcelamento sem juros e pago em taxa ao adquirente. Ajuste
PIX_DISCOUNT_PERCENT, INSTALLMENTS_MAX e INSTALLMENTS_MIN_VALUE no .env com o
que voce realmente for praticar antes de mostrar o site para alguem.

O calculo mora aqui, e nao no serializer, porque o carrinho e o checkout
precisam da mesma conta. Preco a vista calculado em dois lugares diverge no
dia em que o desconto mudar.
"""
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from django.conf import settings

CENTAVO = Decimal('0.01')


def _dec(valor):
    """Decimal a partir de str/int/float sem herdar o lixo binario do float."""
    return Decimal(str(valor))


def desconto_a_vista():
    """O percentual configurado, como Decimal. Zero desliga o recurso."""
    try:
        return _dec(settings.PIX_DISCOUNT_PERCENT)
    except Exception:
        return Decimal('0')


def preco_a_vista(valor):
    """Preco com o desconto de Pix/boleto. None quando nao ha desconto.

    Devolver None, e nao o proprio valor, e de proposito: assim a tela sabe a
    diferenca entre "a vista custa menos" e "nao existe desconto a vista", e
    nao mostra duas vezes o mesmo numero com rotulos diferentes.
    """
    percentual = desconto_a_vista()
    if percentual <= 0:
        return None

    total = _dec(valor)
    if total <= 0:
        return None

    return (total * (100 - percentual) / 100).quantize(
        CENTAVO, rounding=ROUND_HALF_UP
    )


def parcelamento(valor):
    """Em quantas parcelas sem juros o valor cabe, e de quanto cada uma.

    Duas regras que toda loja aplica e que mudam o resultado:

    - parcela minima: 6x de R$ 4,98 nao e oferta, e piada. Abaixo de
      INSTALLMENTS_MIN_VALUE o numero de parcelas cai.
    - a sobra vai na primeira: R$ 77,72 em 6x nao da divisao exata
      (12,953...). Arredondar a parcela para cima cobraria R$ 77,76 de quem
      pagou R$ 77,72. Entao a parcela recorrente e truncada e a diferenca
      entra na primeira - e a soma fecha no centavo.

    Devolve None quando nao da para parcelar (valor baixo ou recurso
    desligado), para a tela simplesmente nao mostrar a linha.
    """
    total = _dec(valor).quantize(CENTAVO)
    maximo = int(settings.INSTALLMENTS_MAX)
    minimo = _dec(settings.INSTALLMENTS_MIN_VALUE)

    if total <= 0 or maximo < 2:
        return None

    cabem = int(total / minimo) if minimo > 0 else maximo
    vezes = min(maximo, cabem)
    if vezes < 2:
        return None

    parcela = (total / vezes).quantize(CENTAVO, rounding=ROUND_DOWN)
    primeira = total - parcela * (vezes - 1)

    return {
        'vezes': vezes,
        'valor': parcela,
        'primeira': primeira,
        'total': total,
    }


def resumo(valor):
    """O bloco de preco inteiro, pronto para o JSON da API.

    Valores como string com duas casas: Decimal cru em JSON sai como 12.9 e o
    preco aparece sem o centavo na tela.
    """
    if valor is None:
        return None

    a_vista = preco_a_vista(valor)
    plano = parcelamento(valor)

    return {
        'total': f'{_dec(valor):.2f}',
        'desconto_a_vista_percentual': int(desconto_a_vista()),
        'a_vista': f'{a_vista:.2f}' if a_vista is not None else None,
        'parcelamento': {
            'vezes': plano['vezes'],
            'valor': f"{plano['valor']:.2f}",
            'primeira': f"{plano['primeira']:.2f}",
            'total': f"{plano['total']:.2f}",
        } if plano else None,
    }
