from django.db.models import (
    Avg,
    Case,
    Count,
    IntegerField,
    Min,
    OuterRef,
    Prefetch,
    Q,
    Subquery,
    Sum,
    Value,
    When,
)
from django.db.models.functions import Coalesce
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import ProductFilter
from .models import Brand, Category, Product, ProductVariant, Review
from .serializers import (
    BrandSerializer,
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    ProductQuestionSerializer,
    ReviewSerializer,
)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    lookup_field = 'slug'


class BrandViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Brand.objects.all()
    serializer_class = BrandSerializer
    lookup_field = 'slug'


# Resumo das avaliações de um produto, usado como subconsulta correlacionada.
_RESUMO_AVALIACOES = (
    Review.objects.filter(product=OuterRef('pk'))
    .values('product')
    .annotate(media=Avg('rating'), total=Count('id'))
)


def _comprou(user, produto):
    """A pessoa tem um pedido não cancelado com este produto?

    Importado aqui dentro para catalog não depender de orders no topo do
    módulo: orders já importa catalog, e a volta fecharia o ciclo.
    """
    from orders.models import Order, OrderItem

    return OrderItem.objects.filter(
        order__customer__user=user,
        variant__product=produto,
    ).exclude(order__status=Order.Status.CANCELLED).exists()


class FlavorListView(APIView):
    """Sabores em uso no catálogo, para montar o filtro da vitrine.

    Sabor não é uma tabela: é um campo de texto na variação. Em vez de criar um
    modelo só para isso, a lista sai de um distinct — o catálogo é a fonte, e
    sabor que ninguém vende não aparece no filtro.
    """

    def get(self, request):
        sabores = (
            ProductVariant.objects.filter(is_active=True, product__is_active=True)
            .exclude(flavor='')
            .values_list('flavor', flat=True)
            .distinct()
            .order_by('flavor')
        )
        return Response(list(sabores))


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    # O preco agora vive nas variacoes, entao ordenar e filtrar por preco
    # significa olhar a variacao mais barata de cada produto. Coalesce resolve a
    # promocao em SQL e Min escolhe o "a partir de"; sem isso, "menor preco"
    # ordenaria pelo preco cheio e um produto em promocao sairia fora de lugar.
    queryset = (
        Product.objects.filter(is_active=True)
        .select_related('category', 'brand')
        .prefetch_related(
            Prefetch('variants', queryset=ProductVariant.objects.filter(is_active=True)),
            'images',
            'nutrition_facts',
            'highlights',
        )
        .annotate(
            effective_price=Min(
                Coalesce('variants__promotional_price', 'variants__price'),
                filter=Q(variants__is_active=True),
            ),
            # Média e contagem vêm por subconsulta, não por mais um JOIN.
            # Agregar variações e avaliações na mesma query multiplicaria as
            # linhas (2 variações x 3 avaliações = 6) e estragaria os dois
            # números em silêncio: o preço mínimo e a contagem de avaliações.
            # A média fica nula sem avaliação, e é isso mesmo: não existe
            # média de nada. Já a contagem tem resposta — é zero.
            rating_average=Subquery(_RESUMO_AVALIACOES.values('media')[:1]),
            review_count=Coalesce(
                Subquery(_RESUMO_AVALIACOES.values('total')[:1]),
                Value(0),
                output_field=IntegerField(),
            ),
        )
    )
    lookup_field = 'slug'
    filterset_class = ProductFilter
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    search_fields = [
        'name', 'description', 'variants__flavor', 'brand__name', 'category__name',
    ]
    ordering_fields = ['effective_price', 'created_at', 'name', 'sales_count']
    ordering = ['-created_at']

    def get_queryset(self):
        """Acrescenta quanto cada produto já vendeu, para ordenar por isso.

        Importado aqui dentro, e não no topo, pelo mesmo motivo de `_comprou`:
        orders já importa catalog, e manter a volta fora do escopo do módulo
        deixa claro que a dependência é pontual.

        Soma por subconsulta, não por mais um `annotate` com JOIN: a query já
        agrega variações e, com dois caminhos multivalorados, as linhas se
        multiplicam e estragam em silêncio tanto o total vendido quanto o
        preço mínimo. É a mesma lição das avaliações.
        """
        from orders.models import Order, OrderItem

        vendas = (
            OrderItem.objects.filter(variant__product=OuterRef('pk'))
            .exclude(order__status=Order.Status.CANCELLED)
            .values('variant__product')
            .annotate(total=Sum('quantity'))
        )
        return super().get_queryset().annotate(
            sales_count=Coalesce(
                Subquery(vendas.values('total')[:1]),
                Value(0),
                output_field=IntegerField(),
            )
        )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProductDetailSerializer
        return ProductListSerializer

    @action(detail=True, methods=['get', 'post'], url_path='avaliacoes')
    def avaliacoes(self, request, slug=None):
        produto = self.get_object()

        if request.method == 'GET':
            avaliacoes = produto.reviews.select_related('user')
            return Response(ReviewSerializer(avaliacoes, many=True).data)

        if not request.user.is_authenticated:
            return Response(
                {'detail': 'Entre na sua conta para avaliar.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if produto.reviews.filter(user=request.user).exists():
            return Response(
                {'detail': 'Você já avaliou este produto.'},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(
            product=produto,
            user=request.user,
            verified_purchase=_comprou(request.user, produto),
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'], url_path='perguntas')
    def perguntas(self, request, slug=None):
        """Perguntas respondidas (GET) e nova pergunta (POST).

        O GET devolve só o que a loja já respondeu: pergunta pendurada sem
        resposta na página do produto é dúvida plantada na vitrine.

        O POST exige conta — não por burocracia, mas porque uma caixa de texto
        pública e anônima na página de cada produto é um mural de spam.
        """
        produto = self.get_object()

        if request.method == 'GET':
            respondidas = (
                produto.questions.exclude(answer='')
                .exclude(answered_at=None)
                .select_related('user')
            )
            return Response(ProductQuestionSerializer(respondidas, many=True).data)

        if not request.user.is_authenticated:
            return Response(
                {'detail': 'Entre na sua conta para perguntar.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = ProductQuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(product=produto, user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True)
    def relacionados(self, request, slug=None):
        """Até 4 produtos parecidos, para o fim da página.

        A ordem da semelhança é: mesma categoria E mesma marca primeiro, depois
        só a categoria, depois só a marca. Sem isso, "relacionado" viraria uma
        lista aleatória, que não ajuda a decidir nada.
        """
        produto = self.get_object()
        parecidos = (
            self.get_queryset()
            .exclude(pk=produto.pk)
            .annotate(
                afinidade=Case(
                    When(
                        category_id=produto.category_id,
                        brand_id=produto.brand_id,
                        then=Value(0),
                    ),
                    When(category_id=produto.category_id, then=Value(1)),
                    When(brand_id=produto.brand_id, then=Value(2)),
                    default=Value(3),
                    output_field=IntegerField(),
                )
            )
            .filter(afinidade__lt=3)
            .order_by('afinidade', 'effective_price')[:4]
        )
        serializer = ProductListSerializer(
            parecidos, many=True, context=self.get_serializer_context()
        )
        return Response(serializer.data)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
