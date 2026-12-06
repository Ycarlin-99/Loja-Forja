"""Testes de carrinho, pedido, estoque e cadastro.

O foco é o que dói se quebrar em silêncio: estoque saindo errado, pedido de uma
conta aparecendo para outra, e o endereço do histórico mudando sozinho.
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from catalog.models import Brand, Category, Product, ProductVariant

from .models import Address, Cart, CartItem, Customer, Order
from .validators import cpf_valido


def criar_cliente(username):
    user = User.objects.create_user(username=username, password='SenhaForte123')
    Customer.objects.create(user=user)
    return user


def criar_endereco(user, cidade='São Paulo'):
    return Address.objects.create(
        customer=user.customer, recipient_name='Fulano', zip_code='01001-000',
        street='Rua Teste', number='100', neighborhood='Centro',
        city=cidade, state='SP',
    )


class BasePedidos(APITestCase):
    def setUp(self):
        categoria = Category.objects.create(name='Proteínas')
        marca = Brand.objects.create(name='Growth')
        self.produto = Product.objects.create(
            name='Whey', brand=marca, category=categoria,
            product_type=Product.ProductType.PROTEIN,
        )
        self.chocolate = ProductVariant.objects.create(
            product=self.produto, flavor='Chocolate', weight_grams=900,
            price=Decimal('100.00'), stock_quantity=10,
        )
        self.morango = ProductVariant.objects.create(
            product=self.produto, flavor='Morango', weight_grams=900,
            price=Decimal('100.00'), stock_quantity=4,
        )
        self.user = criar_cliente('alice')
        self.endereco = criar_endereco(self.user)
        self.client.force_authenticate(self.user)


class CarrinhoTests(BasePedidos):
    def test_dois_sabores_viram_duas_linhas(self):
        """Sabores diferentes não podem somar na mesma linha do carrinho."""
        for variacao in (self.chocolate, self.morango):
            self.client.post(reverse('cart-items'), {'variant_id': variacao.id, 'quantity': 1})

        resposta = self.client.get(reverse('cart'))
        self.assertEqual(len(resposta.data['items']), 2)

    def test_mesmo_sabor_soma_quantidade(self):
        url = reverse('cart-items')
        self.client.post(url, {'variant_id': self.chocolate.id, 'quantity': 2})
        self.client.post(url, {'variant_id': self.chocolate.id, 'quantity': 3})

        resposta = self.client.get(reverse('cart'))
        self.assertEqual(len(resposta.data['items']), 1)
        self.assertEqual(resposta.data['items'][0]['quantity'], 5)

    def test_carrinho_exige_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(
            self.client.get(reverse('cart')).status_code, status.HTTP_403_FORBIDDEN
        )

    @override_settings(SHIPPING_FLAT_RATE='20.00', SHIPPING_FREE_ABOVE='300.00')
    def test_carrinho_informa_frete_e_quanto_falta_para_ser_gratis(self):
        self.client.post(reverse('cart-items'), {'variant_id': self.chocolate.id, 'quantity': 1})
        resposta = self.client.get(reverse('cart'))

        # O DRF serializa DecimalField como string, para não perder precisão.
        self.assertEqual(resposta.data['items_total'], '100.00')
        self.assertEqual(resposta.data['shipping_cost'], '20.00')
        self.assertEqual(resposta.data['total'], '120.00')
        self.assertEqual(resposta.data['falta_para_frete_gratis'], '200.00')

    @override_settings(SHIPPING_FLAT_RATE='20.00', SHIPPING_FREE_ABOVE='300.00')
    def test_frete_gratis_acima_do_limite(self):
        self.client.post(reverse('cart-items'), {'variant_id': self.chocolate.id, 'quantity': 3})
        resposta = self.client.get(reverse('cart'))

        self.assertEqual(resposta.data['shipping_cost'], '0.00')
        self.assertIsNone(resposta.data['falta_para_frete_gratis'])


class CriacaoDePedidoTests(BasePedidos):
    def comprar(self, variacao, qtd=1, endereco=None):
        self.client.post(reverse('cart-items'), {'variant_id': variacao.id, 'quantity': qtd})
        return self.client.post(
            reverse('order-list'), {'address_id': (endereco or self.endereco).id}
        )

    @override_settings(SHIPPING_FLAT_RATE='20.00', SHIPPING_FREE_ABOVE='300.00')
    def test_pedido_soma_frete_no_total(self):
        resposta = self.comprar(self.chocolate, 1)

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['items_amount'], '100.00')
        self.assertEqual(resposta.data['shipping_cost'], '20.00')
        self.assertEqual(resposta.data['total_amount'], '120.00')

    def test_estoque_baixa_na_variacao_certa(self):
        self.comprar(self.chocolate, 3)

        self.chocolate.refresh_from_db()
        self.morango.refresh_from_db()
        self.assertEqual(self.chocolate.stock_quantity, 7)
        self.assertEqual(self.morango.stock_quantity, 4)

    def test_estoque_insuficiente_nao_cria_pedido(self):
        resposta = self.comprar(self.morango, 99)

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)
        self.morango.refresh_from_db()
        self.assertEqual(self.morango.stock_quantity, 4)

    def test_carrinho_esvazia_apos_o_pedido(self):
        self.comprar(self.chocolate, 1)
        self.assertEqual(CartItem.objects.filter(cart__user=self.user).count(), 0)

    def test_carrinho_vazio_nao_vira_pedido(self):
        resposta = self.client.post(reverse('order-list'), {'address_id': self.endereco.id})
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nome_e_sabor_ficam_congelados_no_item(self):
        self.comprar(self.chocolate, 1)
        item = Order.objects.get().items.get()

        self.produto.name = 'Outro nome'
        self.produto.save()
        item.refresh_from_db()

        self.assertEqual(item.product_name, 'Whey')
        self.assertEqual(item.variant_label, 'Chocolate · 900g')

    def test_endereco_fica_congelado_no_pedido(self):
        """Editar o endereço cadastrado não pode reescrever o pedido antigo."""
        self.comprar(self.chocolate, 1)
        pedido = Order.objects.get()

        self.endereco.street = 'Rua Nova'
        self.endereco.city = 'Rio de Janeiro'
        self.endereco.save()
        pedido.refresh_from_db()

        self.assertEqual(pedido.shipping_street, 'Rua Teste')
        self.assertEqual(pedido.shipping_city, 'São Paulo')
        self.assertIn('Rua Teste, 100', pedido.endereco_formatado)

    def test_nao_da_para_usar_endereco_de_outra_conta(self):
        bob = criar_cliente('bob')
        endereco_do_bob = criar_endereco(bob, cidade='Curitiba')

        resposta = self.comprar(self.chocolate, 1, endereco=endereco_do_bob)

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)


class CancelamentoTests(BasePedidos):
    def fazer_pedido(self, qtd=3):
        self.client.post(reverse('cart-items'), {'variant_id': self.chocolate.id, 'quantity': qtd})
        resposta = self.client.post(reverse('order-list'), {'address_id': self.endereco.id})
        return Order.objects.get(pk=resposta.data['id'])

    def test_cancelar_devolve_o_estoque(self):
        pedido = self.fazer_pedido(3)
        self.chocolate.refresh_from_db()
        self.assertEqual(self.chocolate.stock_quantity, 7)

        resposta = self.client.post(reverse('order-cancelar', args=[pedido.id]))

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.chocolate.refresh_from_db()
        self.assertEqual(self.chocolate.stock_quantity, 10)
        pedido.refresh_from_db()
        self.assertEqual(pedido.status, Order.Status.CANCELLED)

    def test_pedido_pago_nao_pode_ser_cancelado_pelo_cliente(self):
        pedido = self.fazer_pedido(1)
        pedido.status = Order.Status.PAID
        pedido.save()

        resposta = self.client.post(reverse('order-cancelar', args=[pedido.id]))

        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.chocolate.refresh_from_db()
        self.assertEqual(self.chocolate.stock_quantity, 9)

    def test_cancelar_duas_vezes_nao_devolve_estoque_em_dobro(self):
        pedido = self.fazer_pedido(2)
        self.client.post(reverse('order-cancelar', args=[pedido.id]))
        self.client.post(reverse('order-cancelar', args=[pedido.id]))

        self.chocolate.refresh_from_db()
        self.assertEqual(self.chocolate.stock_quantity, 10)

    def test_nao_da_para_cancelar_pedido_de_outra_conta(self):
        pedido = self.fazer_pedido(1)

        bob = criar_cliente('bob')
        self.client.force_authenticate(bob)
        resposta = self.client.post(reverse('order-cancelar', args=[pedido.id]))

        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)
        pedido.refresh_from_db()
        self.assertEqual(pedido.status, Order.Status.PENDING)


class ListagemDePedidosTests(BasePedidos):
    def test_cada_conta_ve_so_os_proprios_pedidos(self):
        self.client.post(reverse('cart-items'), {'variant_id': self.chocolate.id, 'quantity': 1})
        self.client.post(reverse('order-list'), {'address_id': self.endereco.id})

        bob = criar_cliente('bob')
        self.client.force_authenticate(bob)
        resposta = self.client.get(reverse('order-list'))

        self.assertEqual(resposta.data['count'], 0)


class CadastroTests(APITestCase):
    def test_cpf_valido_e_guardado_so_com_digitos(self):
        resposta = self.client.post(reverse('register'), {
            'username': 'novo', 'email': 'novo@exemplo.com',
            'password': 'SenhaForte123', 'cpf': '529.982.247-25',
        })
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Customer.objects.get().cpf, '52998224725')

    def test_cpf_invalido_barra_o_cadastro(self):
        resposta = self.client.post(reverse('register'), {
            'username': 'novo', 'email': 'novo@exemplo.com',
            'password': 'SenhaForte123', 'cpf': '111.111.111-11',
        })
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(username='novo').exists())

    def test_cpf_e_opcional(self):
        resposta = self.client.post(reverse('register'), {
            'username': 'semcpf', 'email': 'semcpf@exemplo.com',
            'password': 'SenhaForte123',
        })
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_email_repetido_e_recusado(self):
        criar_cliente('existente').email = 'ja@existe.com'
        User.objects.filter(username='existente').update(email='ja@existe.com')

        resposta = self.client.post(reverse('register'), {
            'username': 'outro', 'email': 'ja@existe.com', 'password': 'SenhaForte123',
        })
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_digitos_verificadores_do_cpf(self):
        self.assertTrue(cpf_valido('52998224725'))
        self.assertFalse(cpf_valido('52998224724'))
        self.assertFalse(cpf_valido('00000000000'))
        self.assertFalse(cpf_valido('123'))
