from decimal import Decimal

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from catalog.models import Brand, Category, Product

from .models import Address, Customer, Order


class RegisterTests(APITestCase):
    def test_register_creates_user_and_customer(self):
        payload = {
            'username': 'joao',
            'email': 'joao@example.com',
            'password': 'senhaforte123',
            'first_name': 'João',
            'phone': '11999999999',
        }
        response = self.client.post('/api/auth/register/', payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='joao')
        self.assertTrue(user.check_password('senhaforte123'))
        self.assertEqual(user.customer.phone, '11999999999')

    def test_register_rejects_short_password(self):
        response = self.client.post('/api/auth/register/', {
            'username': 'maria', 'email': 'maria@example.com', 'password': '123',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CartAndOrderTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='cliente', password='senhaforte123')
        self.customer = Customer.objects.create(user=self.user)
        self.address = Address.objects.create(
            customer=self.customer, recipient_name='Cliente', zip_code='01000-000',
            street='Rua A', number='10', neighborhood='Centro', city='São Paulo', state='SP',
        )
        category = Category.objects.create(name='Proteínas')
        brand = Brand.objects.create(name='Max Titanium')
        self.product = Product.objects.create(
            category=category, brand=brand, name='Whey Protein',
            price=Decimal('150.00'), stock_quantity=10,
        )

    def test_cart_requires_authentication(self):
        response = self.client.get('/api/cart/')
        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    def test_add_item_to_cart(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/cart/items/', {'product_id': self.product.id, 'quantity': 2})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['items'][0]['quantity'], 2)
        self.assertEqual(Decimal(response.data['total']), Decimal('300.00'))

    def test_create_order_decrements_stock_and_clears_cart(self):
        self.client.force_authenticate(user=self.user)
        self.client.post('/api/cart/items/', {'product_id': self.product.id, 'quantity': 3})

        response = self.client.post('/api/orders/', {'address_id': self.address.id})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], Order.Status.PENDING)
        self.assertEqual(Decimal(response.data['total_amount']), Decimal('450.00'))

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 7)

        cart = self.client.get('/api/cart/')
        self.assertEqual(cart.data['items'], [])

    def test_order_with_empty_cart_is_rejected(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/orders/', {'address_id': self.address.id})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
