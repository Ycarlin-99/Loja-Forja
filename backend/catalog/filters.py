import django_filters

from .models import Product


class ProductFilter(django_filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    category = django_filters.CharFilter(field_name='category__slug', lookup_expr='iexact')
    brand = django_filters.CharFilter(field_name='brand__slug', lookup_expr='iexact')
    product_type = django_filters.CharFilter(field_name='product_type', lookup_expr='iexact')

    class Meta:
        model = Product
        fields = ['category', 'brand', 'product_type', 'min_price', 'max_price']
