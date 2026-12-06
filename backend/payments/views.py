import logging

from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from mercadopago.webhook import InvalidWebhookSignatureError, WebhookSignatureValidator
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from orders.models import Order

from . import services
from .models import Payment

logger = logging.getLogger(__name__)


def _assinatura_valida(request):
    """Confere a assinatura da notificacao do Mercado Pago.

    Usa o validador do SDK oficial em vez de reimplementar: a documentacao
    publica nao descreve o manifest do HMAC, e errar o formato faria o site
    descartar notificacao legitima de pagamento em silencio.

    Sem segredo configurado, nao valida. A protecao que ja existe continua
    valendo: o webhook nao confia no corpo do POST, ele reconsulta o pagamento
    na API do Mercado Pago e usa a resposta de la.
    """
    segredo = settings.MERCADOPAGO_WEBHOOK_SECRET
    if not segredo:
        return True

    try:
        WebhookSignatureValidator.validate(
            request.headers.get('x-signature'),
            request.headers.get('x-request-id'),
            request.query_params.get('data.id'),
            segredo,
        )
    except InvalidWebhookSignatureError as exc:
        logger.warning('Webhook do Mercado Pago com assinatura invalida: %s', exc)
        return False
    return True


class CreatePreferenceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        try:
            order = Order.objects.get(pk=order_id, customer=request.user.customer)
        except Order.DoesNotExist:
            return Response({'detail': 'Pedido não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        try:
            preference = services.create_preference(order)
        except services.PaymentGatewayError as exc:
            # O pedido ja existe e continua pendente: o cliente pode tentar pagar
            # de novo sem refazer a compra.
            return Response({'detail': str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        payment, _ = Payment.objects.update_or_create(
            order=order,
            defaults={
                'amount': order.total_amount,
                'preference_id': preference['id'],
                'raw_response': preference,
            },
        )

        return Response({
            'preference_id': preference['id'],
            'init_point': preference.get('init_point'),
            'sandbox_init_point': preference.get('sandbox_init_point'),
        })


@method_decorator(csrf_exempt, name='dispatch')
class WebhookView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        if not _assinatura_valida(request):
            return Response(status=status.HTTP_401_UNAUTHORIZED)

        payment_id = request.query_params.get('data.id') or request.data.get('data', {}).get('id')
        topic = request.query_params.get('type') or request.data.get('type')

        if topic == 'payment' and payment_id:
            try:
                payment_data = services.get_payment(payment_id)
            except services.PaymentGatewayError:
                # 502 (em vez de 500 com traceback) sinaliza ao Mercado Pago que
                # ele deve reenviar a notificacao mais tarde.
                return Response(status=status.HTTP_502_BAD_GATEWAY)

            order_id = payment_data.get('external_reference')
            try:
                payment = Payment.objects.get(order_id=order_id)
            except Payment.DoesNotExist:
                return Response(status=status.HTTP_200_OK)

            mp_status = payment_data.get('status')
            status_map = {
                'approved': Payment.Status.APPROVED,
                'rejected': Payment.Status.REJECTED,
                'cancelled': Payment.Status.CANCELLED,
            }
            payment.status = status_map.get(mp_status, Payment.Status.PENDING)
            payment.external_payment_id = str(payment_id)
            payment.raw_response = payment_data
            payment.save()

            if payment.status == Payment.Status.APPROVED:
                payment.order.status = Order.Status.PAID
                payment.order.save(update_fields=['status'])

        return Response(status=status.HTTP_200_OK)
