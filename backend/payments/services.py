import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

MERCADOPAGO_API_URL = 'https://api.mercadopago.com/checkout/preferences'
MERCADOPAGO_PAYMENTS_URL = 'https://api.mercadopago.com/v1/payments'
REQUEST_TIMEOUT = 10


class PaymentGatewayError(Exception):
    """Falha ao falar com o Mercado Pago.

    Cobre credencial recusada, dados invalidos, timeout e indisponibilidade.
    A mensagem desta excecao vai para o cliente, entao nao deve conter detalhe
    tecnico: o diagnostico completo fica no log do servidor.
    """


def _public_message(status_code):
    """Mensagem destinada ao cliente final.

    Em DEBUG acrescenta a pista tecnica, util durante o desenvolvimento; em
    producao nao se expoe nome de variavel de ambiente para o comprador.
    """
    if status_code in (401, 403):
        message = 'Pagamento indisponivel no momento. Tente novamente mais tarde.'
        if settings.DEBUG:
            message += ' (credenciais recusadas: confira MERCADOPAGO_ACCESS_TOKEN no .env)'
        return message
    if status_code == 400:
        return 'O Mercado Pago recusou os dados deste pedido.'
    return 'O Mercado Pago esta indisponivel no momento. Tente novamente em instantes.'


def _request(method, url, context, **kwargs):
    """Chama o Mercado Pago convertendo qualquer falha em PaymentGatewayError.

    Sem isto, um erro HTTP sobe como excecao nao tratada e a API responde 500
    com o traceback inteiro.
    """
    try:
        response = requests.request(
            method,
            url,
            headers={'Authorization': f'Bearer {settings.MERCADOPAGO_ACCESS_TOKEN}'},
            timeout=REQUEST_TIMEOUT,
            **kwargs,
        )
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        status_code = exc.response.status_code
        logger.error(
            'Mercado Pago respondeu %s em %s: %s',
            status_code, context, exc.response.text[:500],
        )
        raise PaymentGatewayError(_public_message(status_code)) from exc
    except requests.RequestException as exc:
        logger.error('Falha de comunicacao com o Mercado Pago em %s: %s', context, exc)
        raise PaymentGatewayError(
            'Nao foi possivel falar com o Mercado Pago. Tente novamente em instantes.'
        ) from exc
    except ValueError as exc:
        logger.error('Resposta ilegivel do Mercado Pago em %s: %s', context, exc)
        raise PaymentGatewayError(
            'Resposta inesperada do Mercado Pago. Tente novamente em instantes.'
        ) from exc


def _titulo_do_item(item):
    """Nome do produto com o sabor/tamanho, como aparece na fatura."""
    if item.variant_label and item.variant_label != 'Padrão':
        return f'{item.product_name} - {item.variant_label}'
    return item.product_name


def create_preference(order):
    # Usa o nome congelado no pedido, nao o catalogo atual: a cobranca precisa
    # descrever o que a pessoa comprou, mesmo que o produto mude depois.
    items = [
        {
            'title': _titulo_do_item(item),
            'quantity': item.quantity,
            'unit_price': float(item.unit_price),
            'currency_id': 'BRL',
        }
        for item in order.items.all()
    ]

    payload = {
        'items': items,
        'external_reference': str(order.id),
        'back_urls': {
            'success': f'{settings.FRONTEND_URL}/checkout/sucesso',
            'failure': f'{settings.FRONTEND_URL}/checkout/erro',
            'pending': f'{settings.FRONTEND_URL}/checkout/pendente',
        },
        'notification_url': f'{settings.BACKEND_URL}/api/payments/webhook/',
    }

    return _request('POST', MERCADOPAGO_API_URL, f'preferencia do pedido {order.id}', json=payload)


def get_payment(payment_id):
    return _request(
        'GET',
        f'{MERCADOPAGO_PAYMENTS_URL}/{payment_id}',
        f'consulta do pagamento {payment_id}',
    )
