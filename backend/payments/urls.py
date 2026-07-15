from django.urls import path

from .views import CreatePreferenceView, WebhookView

urlpatterns = [
    path('orders/<int:order_id>/preference/', CreatePreferenceView.as_view(), name='create-preference'),
    path('webhook/', WebhookView.as_view(), name='payments-webhook'),
]
