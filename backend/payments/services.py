import requests
from django.conf import settings

MERCADOPAGO_API_URL = 'https://api.mercadopago.com/checkout/preferences'


def create_preference(order):
    items = [
        {
            'title': item.product.name,
            'quantity': item.quantity,
            'unit_price': float(item.unit_price),
            'currency_id': 'BRL',
        }
        for item in order.items.select_related('product')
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

    response = requests.post(
        MERCADOPAGO_API_URL,
        json=payload,
        headers={'Authorization': f'Bearer {settings.MERCADOPAGO_ACCESS_TOKEN}'},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def get_payment(payment_id):
    response = requests.get(
        f'https://api.mercadopago.com/v1/payments/{payment_id}',
        headers={'Authorization': f'Bearer {settings.MERCADOPAGO_ACCESS_TOKEN}'},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()
