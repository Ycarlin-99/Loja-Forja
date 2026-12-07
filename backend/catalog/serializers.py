from rest_framework import serializers

from .models import (
    Brand,
    Category,
    NutritionFact,
    Product,
    ProductImage,
    ProductVariant,
    Review,
)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description']


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ['id', 'name', 'slug']


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'variant', 'is_primary', 'order']


def _url_absoluta(imagem, context):
    if not imagem:
        return None
    request = context.get('request')
    url = imagem.image.url
    return request.build_absolute_uri(url) if request else url


class ReviewSerializer(serializers.ModelSerializer):
    # Só o primeiro nome vai para a tela: sobrenome e e-mail de quem avaliou
    # não têm por que ficar públicos.
    author_name = serializers.CharField(read_only=True)

    class Meta:
        model = Review
        fields = [
            'id', 'rating', 'title', 'comment',
            'author_name', 'verified_purchase', 'created_at',
        ]
        read_only_fields = ['author_name', 'verified_purchase', 'created_at']

    def validate_rating(self, valor):
        if not 1 <= valor <= 5:
            raise serializers.ValidationError('A nota vai de 1 a 5.')
        return valor

    def validate_comment(self, valor):
        texto = (valor or '').strip()
        if len(texto) < 10:
            raise serializers.ValidationError(
                'Escreva um pouco mais: pelo menos 10 caracteres.'
            )
        return texto


class NutritionFactSerializer(serializers.ModelSerializer):
    class Meta:
        model = NutritionFact
        fields = ['id', 'name', 'amount', 'daily_value']


class ProductVariantSerializer(serializers.ModelSerializer):
    current_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    is_on_sale = serializers.BooleanField(read_only=True)
    label = serializers.CharField(read_only=True)
    # Quantas doses o tamanho rende; null quando não dá para calcular.
    servings = serializers.IntegerField(read_only=True)
    image = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = [
            'id', 'flavor', 'weight_grams', 'price', 'promotional_price',
            'current_price', 'stock_quantity', 'in_stock', 'is_on_sale',
            'label', 'servings', 'image',
        ]

    def get_image(self, obj):
        """Imagem daquele sabor, para o seletor trocar a foto junto."""
        return _url_absoluta(obj.images.first(), self.context)


class ProductListSerializer(serializers.ModelSerializer):
    category = serializers.StringRelatedField()
    brand = serializers.StringRelatedField()
    current_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    has_price_range = serializers.BooleanField(read_only=True)
    variant_count = serializers.IntegerField(read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    primary_image = serializers.SerializerMethodField()
    # Preco cheio da variacao mais barata, para o card riscar quando houver
    # promocao. Vem aqui pronto porque o card nao recebe as variacoes.
    list_price = serializers.SerializerMethodField()
    # Anotados no queryset por subconsulta; null quando ninguém avaliou.
    rating_average = serializers.FloatField(read_only=True, allow_null=True)
    review_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'category', 'brand', 'product_type',
            'current_price', 'list_price', 'has_price_range', 'variant_count',
            'in_stock', 'primary_image', 'rating_average', 'review_count',
        ]

    def _variacao_mais_barata(self, obj):
        ativas = obj.active_variants
        return min(ativas, key=lambda v: v.current_price) if ativas else None

    def get_list_price(self, obj):
        variacao = self._variacao_mais_barata(obj)
        if variacao and variacao.is_on_sale:
            # Formatado aqui porque SerializerMethodField nao tem tipo: um
            # Decimal cru sairia como 12.9 no JSON, e o preco apareceria
            # sem o centavo na tela.
            return f'{variacao.price:.2f}'
        return None

    def get_primary_image(self, obj):
        imagem = (
            obj.images.filter(is_primary=True).first()
            or obj.images.first()
        )
        return _url_absoluta(imagem, self.context)


class ProductDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    brand = BrandSerializer(read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    nutrition_facts = NutritionFactSerializer(many=True, read_only=True)
    current_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    max_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    has_price_range = serializers.BooleanField(read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    rating_average = serializers.FloatField(read_only=True, allow_null=True)
    review_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'category', 'brand', 'product_type',
            'description', 'usage_instructions', 'ingredients', 'warnings',
            'serving_size', 'nutrition_facts',
            'current_price', 'max_price', 'has_price_range',
            'in_stock', 'variants', 'images',
            'rating_average', 'review_count', 'created_at',
        ]
