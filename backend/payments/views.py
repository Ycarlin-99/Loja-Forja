from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from orders.models import Order

from . import services
from .models import Payment


class CreatePreferenceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        try:
            order = Order.objects.get(pk=order_id, customer=request.user.customer)
        except Order.DoesNotExist:
            return Response({'detail': 'Pedido não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        preference = services.create_preference(order)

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
        payment_id = request.query_params.get('data.id') or request.data.get('data', {}).get('id')
        topic = request.query_params.get('type') or request.data.get('type')

        if topic == 'payment' and payment_id:
            payment_data = services.get_payment(payment_id)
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
