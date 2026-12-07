"""Rotas de orders que não são ViewSet.

Os ViewSets (addresses, orders) são registrados no roteador único em
core/api.py, junto com os do catálogo, para o índice da API ficar completo.
"""
from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from .views import CartItemView, CartView, RegisterView

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', obtain_auth_token, name='login'),
    path('cart/', CartView.as_view(), name='cart'),
    path('cart/items/', CartItemView.as_view(), name='cart-items'),
    path('cart/items/<int:item_id>/', CartItemView.as_view(), name='cart-item-detail'),
]
