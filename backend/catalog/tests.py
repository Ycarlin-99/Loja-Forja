from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Brand, Category, Product


class CatalogAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.protein = Category.objects.create(name='Proteínas')
        cls.creatine = Category.objects.create(name='Creatinas')
        cls.brand = Brand.objects.create(name='Max Titanium')

        cls.whey = Product.objects.create(
            category=cls.protein, brand=cls.brand, name='Whey Protein',
            product_type=Product.ProductType.PROTEIN, price=Decimal('150.00'),
            stock_quantity=10,
        )
        cls.creatina = Product.objects.create(
            category=cls.creatine, brand=cls.brand, name='Creatina Monohidratada',
            product_type=Product.ProductType.CREATINE, price=Decimal('90.00'),
            stock_quantity=5,
        )
        cls.inactive = Product.objects.create(
            category=cls.protein, brand=cls.brand, name='Produto Inativo',
            price=Decimal('10.00'), is_active=False,
        )

    def test_list_returns_only_active_products(self):
        response = self.client.get('/api/products/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)

    def test_filter_by_category(self):
        response = self.client.get('/api/products/', {'category': self.creatine.slug})
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['name'], 'Creatina Monohidratada')

    def test_search_by_name(self):
        response = self.client.get('/api/products/', {'search': 'whey'})
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['name'], 'Whey Protein')

    def test_product_detail_by_slug(self):
        response = self.client.get(f'/api/products/{self.whey.slug}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Whey Protein')

    def test_promotional_price_is_current_price(self):
        self.whey.promotional_price = Decimal('120.00')
        self.whey.save(update_fields=['promotional_price'])
        response = self.client.get(f'/api/products/{self.whey.slug}/')
        self.assertEqual(Decimal(response.data['current_price']), Decimal('120.00'))
