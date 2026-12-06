import django_filters

from .models import Product


class ProductFilter(django_filters.FilterSet):
    # Filtram pelo preco vigente da variacao mais barata (anotado em
    # ProductViewSet como effective_price), e nao pelo preco cheio: quem busca
    # ate R$ 100 espera ver o item de R$ 149,90 que esta por R$ 89,90.
    min_price = django_filters.NumberFilter(field_name='effective_price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='effective_price', lookup_expr='lte')
    category = django_filters.CharFilter(field_name='category__slug', lookup_expr='iexact')
    brand = django_filters.CharFilter(field_name='brand__slug', lookup_expr='iexact')
    product_type = django_filters.CharFilter(field_name='product_type', lookup_expr='iexact')
    flavor = django_filters.CharFilter(field_name='variants__flavor', lookup_expr='icontains')
    in_stock = django_filters.BooleanFilter(method='filtrar_em_estoque')

    class Meta:
        model = Product
        fields = ['category', 'brand', 'product_type', 'min_price', 'max_price', 'flavor', 'in_stock']

    def filtrar_em_estoque(self, queryset, name, value):
        """Com estoque = pelo menos uma variacao ativa disponivel."""
        condicao = {'variants__is_active': True, 'variants__stock_quantity__gt': 0}
        if value:
            return queryset.filter(**condicao).distinct()
        return queryset.exclude(**condicao).distinct()
