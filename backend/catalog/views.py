from django.db.models import Min, Prefetch, Q
from django.db.models.functions import Coalesce
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets
from rest_framework.filters import OrderingFilter, SearchFilter

from .filters import ProductFilter
from .models import Brand, Category, Product, ProductVariant
from .serializers import (
    BrandSerializer,
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    lookup_field = 'slug'


class BrandViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Brand.objects.all()
    serializer_class = BrandSerializer
    lookup_field = 'slug'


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
        )
        .annotate(
            effective_price=Min(
                Coalesce('variants__promotional_price', 'variants__price'),
                filter=Q(variants__is_active=True),
            )
        )
    )
    lookup_field = 'slug'
    filterset_class = ProductFilter
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    search_fields = [
        'name', 'description', 'variants__flavor', 'brand__name', 'category__name',
    ]
    ordering_fields = ['effective_price', 'created_at', 'name']
    ordering = ['-created_at']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProductDetailSerializer
        return ProductListSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
