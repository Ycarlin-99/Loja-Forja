from rest_framework import generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Address, Cart, CartItem, Order
from .serializers import (
    AddressSerializer,
    CartItemSerializer,
    CartSerializer,
    OrderSerializer,
    RegisterSerializer,
)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(customer=self.request.user.customer)

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user.customer)


def serializar_carrinho(cart, request):
    """Sem o request no contexto, a URL da imagem sai relativa ('/media/...').

    O frontend roda em outra porta, entao um caminho relativo apontaria para o
    servidor do Vite, que nao serve a pasta de midia. O contexto faz o
    serializer devolver a URL absoluta do backend.
    """
    return CartSerializer(cart, context={'request': request}).data


class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get_cart(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    def get(self, request):
        cart = self.get_cart(request)
        return Response(serializar_carrinho(cart, request))


class CartItemView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        serializer = CartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        variant = serializer.validated_data['variant']
        quantity = serializer.validated_data.get('quantity', 1)

        item, created = CartItem.objects.get_or_create(
            cart=cart, variant=variant, defaults={'quantity': quantity}
        )
        if not created:
            item.quantity += quantity
            item.save(update_fields=['quantity'])

        return Response(serializar_carrinho(cart, request), status=status.HTTP_201_CREATED)

    def patch(self, request, item_id):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        try:
            item = cart.items.get(pk=item_id)
        except CartItem.DoesNotExist:
            return Response({'detail': 'Item não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity')
        if quantity is None or int(quantity) < 1:
            return Response({'detail': 'Quantidade inválida.'}, status=status.HTTP_400_BAD_REQUEST)

        item.quantity = int(quantity)
        item.save(update_fields=['quantity'])
        return Response(serializar_carrinho(cart, request))

    def delete(self, request, item_id):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart.items.filter(pk=item_id).delete()
        return Response(serializar_carrinho(cart, request))


class OrderViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Sempre filtrado pelo cliente da requisicao: ninguem le o pedido de
        # outra pessoa, nem passando o id na URL.
        return (
            Order.objects.filter(customer=self.request.user.customer)
            .prefetch_related('items')
        )

    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        pedido = self.get_object()
        try:
            pedido.cancelar()
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(self.get_serializer(pedido).data)
