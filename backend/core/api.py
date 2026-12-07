"""Monta a API num roteador só.

Antes, catalog/urls.py e orders/urls.py tinham cada um o seu DefaultRouter, e os
dois eram incluídos no mesmo prefixo `api/`. Como só uma rota pode responder em
`/api/`, a primeira ganhava: o índice da API mostrava apenas produtos,
categorias e marcas, e omitia pedidos e endereços — que funcionavam, mas ficavam
invisíveis para quem explorava a API.

Com um roteador só, o índice fica completo. E como ele é escrito à mão aqui,
também lista carrinho, autenticação, pagamento e assistente, que não são
ViewSets e nunca apareceriam sozinhos.
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.routers import SimpleRouter

from catalog.views import (
    BrandViewSet,
    CategoryViewSet,
    FlavorListView,
    ProductViewSet,
)
from orders.views import AddressViewSet, OrderViewSet

# SimpleRouter em vez de DefaultRouter: o índice é o api_root abaixo, e assim a
# API não ganha também as variantes `.json` de cada rota, que dobravam a
# quantidade de URLs sem oferecer nada que o header Accept já não resolva.
router = SimpleRouter()
router.register('products', ProductViewSet, basename='product')
router.register('categories', CategoryViewSet, basename='category')
router.register('brands', BrandViewSet, basename='brand')
router.register('addresses', AddressViewSet, basename='address')
router.register('orders', OrderViewSet, basename='order')


@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request, format=None):
    """Índice da API: por onde começar."""

    def url(nome):
        return reverse(nome, request=request, format=format)

    raiz = reverse('api-root', request=request)

    return Response({
        # Catálogo - aberto, sem login.
        'products': url('product-list'),
        'categories': url('category-list'),
        'brands': url('brand-list'),
        'flavors': url('flavor-list'),

        # Conta.
        'register': url('register'),
        'login': url('login'),
        'addresses': url('address-list'),

        # Compra - exigem o header Authorization: Token <token>.
        'cart': url('cart'),
        'cart_items': url('cart-items'),
        'orders': url('order-list'),
        # Rotas com id não podem ser revertidas sem um pedido real; vão como
        # modelo para quem está explorando saber que existem.
        'order_cancel': f'{raiz}orders/{{id}}/cancelar/',
        'payment_preference': f'{raiz}payments/orders/{{id}}/preference/',

        # Integrações.
        'payment_webhook': url('payments-webhook'),
        'assistant_chat': url('assistant-chat'),
    })
