"""Testes do catálogo.

Cobrem o que a refatoração de variações introduziu e os bugs que já apareceram
uma vez: slug colidindo entre marcas, e preço promocional ignorado na ordenação
e no filtro.
"""
from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Brand, Category, Product, ProductVariant


def criar_produto(nome, marca, categoria, variacoes, tipo=Product.ProductType.OTHER):
    """variacoes: lista de (sabor, peso, preco, promo, estoque)."""
    produto = Product.objects.create(
        name=nome, brand=marca, category=categoria, product_type=tipo
    )
    for posicao, (sabor, peso, preco, promo, estoque) in enumerate(variacoes):
        ProductVariant.objects.create(
            product=produto, flavor=sabor, weight_grams=peso,
            price=Decimal(preco), stock_quantity=estoque, position=posicao,
            promotional_price=Decimal(promo) if promo else None,
        )
    return produto


class BaseCatalogo(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.categoria = Category.objects.create(name='Proteínas')
        cls.growth = Brand.objects.create(name='Growth')
        cls.max_t = Brand.objects.create(name='Max Titanium')


class SlugTests(BaseCatalogo):
    def test_marcas_diferentes_com_mesmo_nome_nao_colidem(self):
        """Dois produtos de mesmo nome e marcas diferentes precisam coexistir.

        Isto quebrava o seed com UNIQUE constraint failed.
        """
        a = criar_produto('Creatina', self.growth, self.categoria, [('', 300, '79.90', None, 5)])
        b = criar_produto('Creatina', self.max_t, self.categoria, [('', 300, '89.90', None, 5)])

        self.assertNotEqual(a.slug, b.slug)
        self.assertEqual(a.slug, 'creatina')
        self.assertEqual(b.slug, 'creatina-max-titanium')

    def test_terceira_marca_com_mesmo_nome_de_produto(self):
        criar_produto('Creatina', self.growth, self.categoria, [('', 300, '79.90', None, 1)])
        criar_produto('Creatina', self.max_t, self.categoria, [('', 300, '89.90', None, 1)])
        terceira = Brand.objects.create(name='Probiótica')
        c = criar_produto('Creatina', terceira, self.categoria, [('', 150, '49.90', None, 1)])

        self.assertEqual(c.slug, 'creatina-probiotica')
        self.assertEqual(Product.objects.filter(slug=c.slug).count(), 1)


class PrecoDoProdutoTests(BaseCatalogo):
    def test_current_price_e_o_menor_entre_as_variacoes(self):
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '129.90', None, 10),
            ('Morango', 900, '129.90', '109.90', 10),
        ])
        self.assertEqual(produto.current_price, Decimal('109.90'))
        self.assertEqual(produto.max_price, Decimal('129.90'))
        self.assertTrue(produto.has_price_range)

    def test_produto_com_uma_variacao_nao_tem_faixa(self):
        produto = criar_produto('Albumina', self.growth, self.categoria, [
            ('Baunilha', 500, '44.90', None, 3),
        ])
        self.assertFalse(produto.has_price_range)

    def test_em_estoque_considera_qualquer_variacao(self):
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '129.90', None, 0),
            ('Morango', 900, '129.90', None, 4),
        ])
        self.assertTrue(produto.in_stock)

    def test_sem_nenhuma_variacao_com_estoque_fica_fora(self):
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '129.90', None, 0),
        ])
        self.assertFalse(produto.in_stock)

    def test_variacao_inativa_nao_entra_no_preco(self):
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '129.90', None, 5),
            ('Morango', 900, '49.90', None, 5),
        ])
        barata = produto.variants.get(flavor='Morango')
        barata.is_active = False
        barata.save()
        produto.refresh_from_db()
        self.assertEqual(produto.current_price, Decimal('129.90'))


class ApiCatalogoTests(BaseCatalogo):
    def setUp(self):
        self.url = reverse('product-list')
        self.barato = criar_produto('Vitamina C', self.growth, self.categoria, [
            ('', None, '29.90', None, 10),
        ])
        # Preço cheio alto, promocional baixo: é aqui que a ordenação errava.
        self.promocional = criar_produto('Beta-Alanina', self.max_t, self.categoria, [
            ('', 150, '79.90', '64.90', 10),
        ])
        self.caro = criar_produto('Creatina', self.growth, self.categoria, [
            ('', 300, '69.90', None, 10),
        ])

    def test_ordenacao_usa_o_preco_que_a_pessoa_paga(self):
        resposta = self.client.get(self.url, {'ordering': 'effective_price'})
        nomes = [p['name'] for p in resposta.data['results']]
        # 29.90, depois 64.90 (promoção), depois 69.90.
        self.assertEqual(nomes, ['Vitamina C', 'Beta-Alanina', 'Creatina'])

    def test_filtro_de_preco_maximo_enxerga_a_promocao(self):
        """Quem busca até R$ 65 tem que ver o item de 79,90 que está por 64,90."""
        resposta = self.client.get(self.url, {'max_price': '65'})
        nomes = {p['name'] for p in resposta.data['results']}
        self.assertIn('Beta-Alanina', nomes)
        self.assertNotIn('Creatina', nomes)

    def test_card_traz_preco_cheio_para_riscar(self):
        resposta = self.client.get(self.url, {'search': 'Beta'})
        item = resposta.data['results'][0]
        # O DRF serializa DecimalField como string, para não perder precisão.
        self.assertEqual(item['current_price'], '64.90')
        self.assertEqual(item['list_price'], '79.90')

    def test_sem_promocao_nao_manda_preco_riscado(self):
        resposta = self.client.get(self.url, {'search': 'Vitamina'})
        self.assertIsNone(resposta.data['results'][0]['list_price'])

    def test_filtro_somente_em_estoque(self):
        esgotado = criar_produto('Esgotado', self.max_t, self.categoria, [
            ('', None, '10.00', None, 0),
        ])
        resposta = self.client.get(self.url, {'in_stock': 'true'})
        nomes = {p['name'] for p in resposta.data['results']}
        self.assertNotIn(esgotado.name, nomes)
        self.assertIn('Vitamina C', nomes)

    def test_resposta_informa_total_de_paginas(self):
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        for campo in ('count', 'total_pages', 'current_page', 'page_size'):
            self.assertIn(campo, resposta.data)
        self.assertEqual(resposta.data['total_pages'], 1)

    def test_detalhe_lista_as_variacoes(self):
        produto = criar_produto('Whey', self.max_t, self.categoria, [
            ('Chocolate', 900, '129.90', None, 5),
            ('Morango', 900, '139.90', None, 0),
        ])
        resposta = self.client.get(reverse('product-detail', args=[produto.slug]))
        self.assertEqual(len(resposta.data['variants']), 2)
        morango = next(v for v in resposta.data['variants'] if v['flavor'] == 'Morango')
        self.assertFalse(morango['in_stock'])
        self.assertEqual(morango['label'], 'Morango · 900g')

    def test_produto_inativo_nao_aparece(self):
        self.caro.is_active = False
        self.caro.save()
        resposta = self.client.get(self.url)
        nomes = {p['name'] for p in resposta.data['results']}
        self.assertNotIn('Creatina', nomes)
