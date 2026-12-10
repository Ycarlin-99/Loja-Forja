"""Testes do catálogo.

Cobrem o que a refatoração de variações introduziu e os bugs que já apareceram
uma vez: slug colidindo entre marcas, e preço promocional ignorado na ordenação
e no filtro.
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Brand, Category, NutritionFact, Product, ProductVariant, Review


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


class InformacoesDoRotuloTests(BaseCatalogo):
    """Modo de uso, ingredientes, advertências e tabela nutricional."""

    def setUp(self):
        self.produto = criar_produto(
            'Whey', self.growth, self.categoria,
            [('Chocolate', 900, '129.90', None, 5), ('Chocolate', 1800, '239.90', None, 3)],
            tipo=Product.ProductType.PROTEIN,
        )
        self.produto.serving_size = '30 g (1 scoop)'
        self.produto.serving_grams = 30
        self.produto.usage_instructions = 'Dilua 1 porção em 200 ml de água.'
        self.produto.ingredients = 'Proteína do soro do leite.'
        self.produto.warnings = 'Contém derivados de leite.'
        self.produto.save()

        for i, (nome, qtd, vd) in enumerate([
            ('Valor energético', '120 kcal', '6%'),
            ('Proteínas', '24 g', '48%'),
            ('Creatina', '3,0 g', '**'),
        ]):
            NutritionFact.objects.create(
                product=self.produto, name=nome, amount=qtd, daily_value=vd, position=i
            )

    def detalhe(self):
        return self.client.get(reverse('product-detail', args=[self.produto.slug])).data

    def test_detalhe_traz_as_informacoes_do_rotulo(self):
        d = self.detalhe()
        self.assertEqual(d['serving_size'], '30 g (1 scoop)')
        self.assertIn('200 ml', d['usage_instructions'])
        self.assertIn('soro do leite', d['ingredients'])
        self.assertIn('leite', d['warnings'])

    def test_tabela_vem_na_ordem_cadastrada(self):
        d = self.detalhe()
        nomes = [linha['name'] for linha in d['nutrition_facts']]
        self.assertEqual(nomes, ['Valor energético', 'Proteínas', 'Creatina'])

    def test_valor_diario_nao_estabelecido_passa_como_texto(self):
        """O rótulo usa ** quando não há %VD; número nenhum representa isso."""
        d = self.detalhe()
        creatina = next(l for l in d['nutrition_facts'] if l['name'] == 'Creatina')
        self.assertEqual(creatina['daily_value'], '**')

    def test_rendimento_por_tamanho(self):
        """900 g e 1,8 kg do mesmo produto rendem números diferentes."""
        variacoes = {v['weight_grams']: v['servings'] for v in self.detalhe()['variants']}
        self.assertEqual(variacoes[900], 30)
        self.assertEqual(variacoes[1800], 60)

    def test_sem_porcao_em_gramas_nao_calcula_rendimento(self):
        self.produto.serving_grams = None
        self.produto.save()
        for variacao in self.detalhe()['variants']:
            self.assertIsNone(variacao['servings'])

    def test_produto_sem_informacoes_responde_com_campos_vazios(self):
        """A página precisa saber esconder as abas, não quebrar."""
        simples = criar_produto('Sem ficha', self.max_t, self.categoria, [
            ('', None, '10.00', None, 1),
        ])
        d = self.client.get(reverse('product-detail', args=[simples.slug])).data

        self.assertEqual(d['usage_instructions'], '')
        self.assertEqual(d['nutrition_facts'], [])

    def test_mesmo_nutriente_nao_pode_repetir_no_produto(self):
        from django.db import IntegrityError

        with self.assertRaises(IntegrityError):
            NutritionFact.objects.create(
                product=self.produto, name='Proteínas', amount='99 g'
            )

    def test_listagem_nao_carrega_a_ficha(self):
        """O card não usa esses campos; mandá-los inflaria a vitrine inteira."""
        item = self.client.get(reverse('product-list')).data['results'][0]
        self.assertNotIn('nutrition_facts', item)
        self.assertNotIn('usage_instructions', item)


class AvaliacoesTests(BaseCatalogo):
    def setUp(self):
        self.produto = criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '100.00', None, 5),
            ('Morango', 900, '120.00', None, 5),
        ])
        self.url = reverse('product-avaliacoes', args=[self.produto.slug])
        self.alice = User.objects.create_user('alice', password='SenhaForte123', first_name='Alice')
        self.bob = User.objects.create_user('bob', password='SenhaForte123')

    def avaliar(self, user, nota=5, comentario='Produto muito bom, recomendo bastante.'):
        self.client.force_authenticate(user)
        return self.client.post(self.url, {'rating': nota, 'comment': comentario})

    def test_cliente_logado_consegue_avaliar(self):
        resposta = self.avaliar(self.alice, 4)

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['rating'], 4)
        self.assertEqual(resposta.data['author_name'], 'Alice')

    def test_visitante_deslogado_nao_avalia(self):
        resposta = self.client.post(self.url, {'rating': 5, 'comment': 'Muito bom mesmo.'})
        self.assertEqual(resposta.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Review.objects.count(), 0)

    def test_mesma_pessoa_nao_avalia_duas_vezes(self):
        """Sem isso, dá para inflar a nota de um produto repetindo o envio."""
        self.avaliar(self.alice)
        segunda = self.avaliar(self.alice)

        self.assertEqual(segunda.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Review.objects.count(), 1)

    def test_nota_fora_da_escala_e_recusada(self):
        for nota in (0, 6, -1):
            resposta = self.avaliar(self.alice, nota)
            self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_comentario_curto_demais_e_recusado(self):
        resposta = self.avaliar(self.alice, 5, 'bom')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sem_compra_nao_marca_como_verificada(self):
        resposta = self.avaliar(self.alice)
        self.assertFalse(resposta.data['verified_purchase'])

    def test_quem_comprou_entra_como_compra_verificada(self):
        from orders.models import Address, Customer, Order, OrderItem

        Customer.objects.create(user=self.alice)
        endereco = Address.objects.create(
            customer=self.alice.customer, recipient_name='Alice', zip_code='01001-000',
            street='Rua A', number='1', neighborhood='Centro', city='SP', state='SP',
        )
        pedido = Order.objects.create(
            customer=self.alice.customer, address=endereco, total_amount=100,
        )
        OrderItem.objects.create(
            order=pedido, variant=self.produto.variants.first(), quantity=1,
            unit_price=100, product_name='Whey', variant_label='Chocolate · 900g',
        )

        resposta = self.avaliar(self.alice)
        self.assertTrue(resposta.data['verified_purchase'])

    def test_listagem_de_avaliacoes_e_publica(self):
        self.avaliar(self.alice, 5)
        self.client.force_authenticate(None)

        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)

    def test_avaliacao_nao_expoe_dado_pessoal(self):
        self.alice.last_name = 'Sobrenome'
        self.alice.email = 'alice@exemplo.com'
        self.alice.save()
        self.avaliar(self.alice)
        self.client.force_authenticate(None)

        bruto = str(self.client.get(self.url).data)
        self.assertNotIn('Sobrenome', bruto)
        self.assertNotIn('alice@exemplo.com', bruto)

    def test_media_e_contagem_aparecem_no_produto(self):
        self.avaliar(self.alice, 5)
        self.avaliar(self.bob, 3)
        self.client.force_authenticate(None)

        d = self.client.get(reverse('product-detail', args=[self.produto.slug])).data
        self.assertEqual(d['rating_average'], 4.0)
        self.assertEqual(d['review_count'], 2)

    def test_produto_sem_avaliacao_nao_inventa_nota(self):
        d = self.client.get(reverse('product-detail', args=[self.produto.slug])).data
        self.assertIsNone(d['rating_average'])
        self.assertEqual(d['review_count'], 0)

    def test_avaliacoes_nao_corrompem_o_preco_minimo(self):
        """Agregar variações e avaliações na mesma query multiplica as linhas.

        Com 2 variações e 3 avaliações, um JOIN ingênuo produz 6 linhas: a
        contagem viraria 6 e o preço mínimo poderia sair errado. Este teste
        falha se alguém trocar a subconsulta por mais um annotate.
        """
        carol = User.objects.create_user('carol', password='SenhaForte123')
        for user in (self.alice, self.bob, carol):
            self.avaliar(user, 3)
        self.client.force_authenticate(None)

        d = self.client.get(reverse('product-detail', args=[self.produto.slug])).data

        self.assertEqual(d['review_count'], 3)
        self.assertEqual(d['current_price'], '100.00')
        self.assertEqual(len(d['variants']), 2)

    def test_relacionados_trazem_produtos_da_mesma_categoria(self):
        irmao = criar_produto('Whey Isolado', self.growth, self.categoria, [
            ('', 900, '150.00', None, 2),
        ])
        outra = Category.objects.create(name='Creatinas')
        criar_produto('Creatina', self.max_t, outra, [('', 300, '80.00', None, 2)])

        resposta = self.client.get(reverse('product-relacionados', args=[self.produto.slug]))
        nomes = [p['name'] for p in resposta.data]

        self.assertIn(irmao.name, nomes)
        self.assertNotIn(self.produto.name, nomes)

    def test_relacionados_no_maximo_quatro(self):
        for i in range(6):
            criar_produto(f'Outro {i}', self.growth, self.categoria, [
                ('', 900, '90.00', None, 1),
            ])
        resposta = self.client.get(reverse('product-relacionados', args=[self.produto.slug]))
        self.assertLessEqual(len(resposta.data), 4)


class SaboresTests(BaseCatalogo):
    def test_lista_sabores_em_uso_sem_repetir(self):
        criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '100.00', None, 1),
            ('Morango', 900, '100.00', None, 1),
        ])
        criar_produto('Albumina', self.max_t, self.categoria, [
            ('Chocolate', 500, '40.00', None, 1),
            ('', 500, '40.00', None, 1),
        ])

        resposta = self.client.get(reverse('flavor-list'))

        self.assertEqual(resposta.data, ['Chocolate', 'Morango'])

    def test_sabor_de_produto_inativo_nao_entra(self):
        produto = criar_produto('Sumido', self.growth, self.categoria, [
            ('Abacaxi', 900, '100.00', None, 1),
        ])
        produto.is_active = False
        produto.save()

        self.assertNotIn('Abacaxi', self.client.get(reverse('flavor-list')).data)

    def test_filtro_por_sabor(self):
        criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '100.00', None, 1),
        ])
        criar_produto('BCAA', self.max_t, self.categoria, [
            ('Limão', 200, '70.00', None, 1),
        ])

        resposta = self.client.get(reverse('product-list'), {'flavor': 'limão'})
        nomes = [p['name'] for p in resposta.data['results']]

        self.assertEqual(nomes, ['BCAA'])


class SelosEPrecoPorDoseTests(BaseCatalogo):
    """Os números que o card e o seletor de tamanho mostram prontos.

    Saem do servidor porque o card da vitrine não recebe as variações: se a
    tela tivesse de calcular desconto, ela precisaria dos dois preços de cada
    variação só para escrever "-20%".
    """

    def test_desconto_percentual_sai_da_variacao_mais_barata(self):
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '100.00', '80.00', 5),
            ('Morango', 900, '200.00', None, 5),
        ])

        d = self.client.get(reverse('product-list')).data['results'][0]

        self.assertEqual(d['discount_percent'], 20)
        self.assertEqual(d['current_price'], '80.00')
        self.assertEqual(produto.discount_percent, 20)

    def test_produto_sem_promocao_nao_tem_selo(self):
        criar_produto('Whey', self.growth, self.categoria, [
            ('', 900, '100.00', None, 5),
        ])

        d = self.client.get(reverse('product-list')).data['results'][0]

        self.assertIsNone(d['discount_percent'])

    def test_estoque_baixo_vira_aviso_so_quando_ainda_da_para_comprar(self):
        pouco = criar_produto('Quase', self.growth, self.categoria, [
            ('', 900, '100.00', None, 2),
        ])
        esgotado = criar_produto('Zerado', self.max_t, self.categoria, [
            ('', 900, '100.00', None, 0),
        ])

        self.assertTrue(pouco.low_stock)
        # Fora de estoque não é "últimas unidades": o selo diria para correr
        # atrás de algo que não dá para comprar.
        self.assertFalse(esgotado.low_stock)

    def test_preco_por_dose_usa_a_porcao_do_produto(self):
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('', 900, '120.00', None, 5),
        ])
        produto.serving_grams = 30
        produto.save()

        d = self.client.get(reverse('product-detail', args=[produto.slug])).data
        variacao = d['variants'][0]

        self.assertEqual(variacao['servings'], 30)
        self.assertEqual(variacao['price_per_serving'], '4.00')

    def test_preco_por_dose_usa_o_preco_promocional(self):
        """Quem está em promoção paga menos por dose, e é esse o número útil."""
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('', 900, '120.00', '60.00', 5),
        ])
        produto.serving_grams = 30
        produto.save()

        variacao = produto.variants.first()
        self.assertEqual(variacao.price_per_serving, Decimal('2.00'))

    def test_sem_porcao_cadastrada_nao_inventa_dose(self):
        produto = criar_produto('Multivitamínico', self.growth, self.categoria, [
            ('', None, '50.00', None, 5),
        ])

        d = self.client.get(reverse('product-detail', args=[produto.slug])).data

        self.assertIsNone(d['variants'][0]['servings'])
        self.assertIsNone(d['variants'][0]['price_per_serving'])


class PrecoNaApiTests(BaseCatalogo):
    def test_vitrine_traz_preco_a_vista_e_parcelamento(self):
        criar_produto('Whey', self.growth, self.categoria, [
            ('', 900, '199.90', None, 5),
        ])

        d = self.client.get(reverse('product-list')).data['results'][0]

        self.assertEqual(d['preco']['total'], '199.90')
        self.assertEqual(d['preco']['a_vista'], '179.91')
        self.assertEqual(d['preco']['parcelamento']['vezes'], 6)

    def test_cada_variacao_tem_o_proprio_bloco_de_preco(self):
        """Trocar de tamanho troca o parcelado junto, não só o valor."""
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('', 900, '100.00', None, 5),
            ('', 1800, '180.00', None, 5),
        ])

        d = self.client.get(reverse('product-detail', args=[produto.slug])).data
        precos = {v['weight_grams']: v['preco'] for v in d['variants']}

        self.assertEqual(precos[900]['a_vista'], '90.00')
        self.assertEqual(precos[1800]['a_vista'], '162.00')


class DestaquesTests(BaseCatalogo):
    def test_destaques_chegam_na_ordem_cadastrada(self):
        from .models import ProductHighlight

        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('', 900, '100.00', None, 5),
        ])
        ProductHighlight.objects.create(
            product=produto, title='Segundo', text='Texto B', position=2
        )
        ProductHighlight.objects.create(
            product=produto, title='Primeiro', text='Texto A', position=1
        )

        d = self.client.get(reverse('product-detail', args=[produto.slug])).data

        self.assertEqual([h['title'] for h in d['highlights']], ['Primeiro', 'Segundo'])


class PerguntasTests(BaseCatalogo):
    def setUp(self):
        self.produto = criar_produto('Whey', self.growth, self.categoria, [
            ('', 900, '100.00', None, 5),
        ])
        self.url = reverse('product-perguntas', args=[self.produto.slug])
        self.alice = User.objects.create_user(
            'alice', password='SenhaForte123', first_name='Alice'
        )

    def perguntar(self, texto='Esse whey contém lactose?'):
        self.client.force_authenticate(self.alice)
        return self.client.post(self.url, {'question': texto})

    def test_cliente_logado_consegue_perguntar(self):
        resposta = self.perguntar()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['author_name'], 'Alice')

    def test_visitante_deslogado_nao_pergunta(self):
        from .models import ProductQuestion

        resposta = self.client.post(self.url, {'question': 'Contém lactose?'})

        self.assertEqual(resposta.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(ProductQuestion.objects.count(), 0)

    def test_pergunta_curta_demais_e_recusada(self):
        resposta = self.perguntar('ok?')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pergunta_sem_resposta_nao_aparece_no_site(self):
        """Dúvida pendurada na vitrine afasta quem lê, não informa."""
        self.perguntar()
        self.client.force_authenticate(None)

        resposta = self.client.get(self.url)

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data, [])

    def test_pergunta_respondida_aparece(self):
        from .models import ProductQuestion

        self.perguntar()
        pergunta = ProductQuestion.objects.get()
        pergunta.answer = 'Sim, contém lactose. O rótulo traz a informação completa.'
        pergunta.save()
        self.client.force_authenticate(None)

        resposta = self.client.get(self.url)

        self.assertEqual(len(resposta.data), 1)
        self.assertIn('contém lactose', resposta.data[0]['answer'])

    def test_data_da_resposta_acompanha_a_resposta(self):
        """Dois campos soltos no admin garantem o dia em que um fica sem o outro."""
        from .models import ProductQuestion

        self.perguntar()
        pergunta = ProductQuestion.objects.get()
        self.assertIsNone(pergunta.answered_at)

        pergunta.answer = 'Sim, contém lactose.'
        pergunta.save()
        self.assertIsNotNone(pergunta.answered_at)

        # Apagar a resposta tira a pergunta do site e limpa a data junto.
        pergunta.answer = ''
        pergunta.save()
        self.assertIsNone(pergunta.answered_at)

    def test_pergunta_nao_expoe_dado_pessoal(self):
        from .models import ProductQuestion

        self.alice.last_name = 'Sobrenome'
        self.alice.email = 'alice@exemplo.com'
        self.alice.save()
        self.perguntar()
        pergunta = ProductQuestion.objects.get()
        pergunta.answer = 'Sim, contém.'
        pergunta.save()
        self.client.force_authenticate(None)

        bruto = str(self.client.get(self.url).data)
        self.assertNotIn('Sobrenome', bruto)
        self.assertNotIn('alice@exemplo.com', bruto)

    def test_cliente_nao_responde_a_propria_pergunta(self):
        """A resposta é da loja. Vir do corpo do POST deixaria qualquer pessoa
        publicar uma resposta assinada como se fosse da loja."""
        from .models import ProductQuestion

        self.client.force_authenticate(self.alice)
        self.client.post(self.url, {
            'question': 'Esse whey contém lactose?',
            'answer': 'Não contém lactose nenhuma, pode tomar sem medo.',
        })

        self.assertEqual(ProductQuestion.objects.get().answer, '')


class MaisVendidosTests(BaseCatalogo):
    def _vender(self, produto, quantidade):
        from orders.models import Address, Customer, Order, OrderItem

        user = User.objects.create_user(
            f'cliente{produto.pk}{quantidade}', password='SenhaForte123'
        )
        Customer.objects.create(user=user)
        endereco = Address.objects.create(
            customer=user.customer, recipient_name='X', zip_code='01001-000',
            street='Rua A', number='1', neighborhood='Centro', city='SP', state='SP',
        )
        pedido = Order.objects.create(
            customer=user.customer, address=endereco, total_amount=100,
        )
        OrderItem.objects.create(
            order=pedido, variant=produto.variants.first(), quantity=quantidade,
            unit_price=100, product_name=produto.name, variant_label='Padrão',
        )
        return pedido

    def test_ordena_pelo_que_mais_saiu(self):
        pouco = criar_produto('Pouco vendido', self.growth, self.categoria, [
            ('', 900, '100.00', None, 50),
        ])
        muito = criar_produto('Mais vendido', self.max_t, self.categoria, [
            ('', 900, '100.00', None, 50),
        ])
        self._vender(pouco, 1)
        self._vender(muito, 9)

        resposta = self.client.get(reverse('product-list'), {'ordering': '-sales_count'})
        nomes = [p['name'] for p in resposta.data['results']]

        self.assertEqual(nomes[:2], ['Mais vendido', 'Pouco vendido'])

    def test_pedido_cancelado_nao_conta_como_venda(self):
        from orders.models import Order

        produto = criar_produto('Cancelado', self.growth, self.categoria, [
            ('', 900, '100.00', None, 50),
        ])
        outro = criar_produto('Normal', self.max_t, self.categoria, [
            ('', 900, '100.00', None, 50),
        ])
        pedido = self._vender(produto, 20)
        pedido.status = Order.Status.CANCELLED
        pedido.save()
        self._vender(outro, 1)

        resposta = self.client.get(reverse('product-list'), {'ordering': '-sales_count'})
        nomes = [p['name'] for p in resposta.data['results']]

        self.assertEqual(nomes[0], 'Normal')

    def test_vendas_nao_corrompem_o_preco_minimo(self):
        """Mesma lição das avaliações: dois caminhos multivalorados na mesma
        query multiplicam as linhas. Este teste falha se alguém trocar a
        subconsulta das vendas por mais um annotate com JOIN."""
        produto = criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '100.00', None, 50),
            ('Morango', 900, '150.00', None, 50),
        ])
        self._vender(produto, 3)
        self._vender(produto, 4)

        d = self.client.get(
            reverse('product-list'), {'ordering': '-sales_count'}
        ).data['results'][0]

        self.assertEqual(d['current_price'], '100.00')
        self.assertEqual(d['variant_count'], 2)


class PainelDeGestaoTests(BaseCatalogo):
    """O painel do lojista: duplicar um produto e a trava de remoção.

    Entram aqui porque mexem em dado, não em layout: duplicar errado cria
    produto com o estoque de outro, e apagar errado reescreve o pedido de
    quem comprou.
    """

    def setUp(self):
        from django.contrib.admin.sites import AdminSite

        from .admin import ProductAdmin

        self.admin = ProductAdmin(Product, AdminSite())
        self.produto = criar_produto('Whey', self.growth, self.categoria, [
            ('Chocolate', 900, '100.00', None, 40),
            ('Morango', 900, '120.00', '90.00', 25),
        ])

    def _requisicao(self):
        """Requisição mínima com suporte a mensagens, que as ações usam."""
        from django.contrib.messages.storage.fallback import FallbackStorage
        from django.test import RequestFactory

        request = RequestFactory().post('/admin/catalog/product/')
        request.user = User.objects.create_superuser('lojista', 'l@x.com', 'SenhaForte123')
        request.session = {}
        request._messages = FallbackStorage(request)
        return request

    def _vender(self, produto):
        from orders.models import Address, Customer, Order, OrderItem

        user = User.objects.create_user('comprador', password='SenhaForte123')
        Customer.objects.create(user=user)
        endereco = Address.objects.create(
            customer=user.customer, recipient_name='X', zip_code='01001-000',
            street='Rua A', number='1', neighborhood='Centro', city='SP', state='SP',
        )
        pedido = Order.objects.create(
            customer=user.customer, address=endereco, total_amount=100,
        )
        OrderItem.objects.create(
            order=pedido, variant=produto.variants.first(), quantity=1,
            unit_price=100, product_name=produto.name, variant_label='Chocolate · 900g',
        )

    # ---------- duplicar ----------

    def test_duplicar_copia_as_variacoes(self):
        from .models import ProductHighlight

        ProductHighlight.objects.create(
            product=self.produto, title='24 g de proteína', text='Por porção.'
        )
        NutritionFact.objects.create(
            product=self.produto, name='Proteínas', amount='24 g', daily_value='48%'
        )

        self.admin.duplicar(self._requisicao(), Product.objects.filter(pk=self.produto.pk))

        copia = Product.objects.get(name='Whey (cópia)')
        self.assertEqual(copia.variants.count(), 2)
        self.assertEqual(copia.highlights.count(), 1)
        self.assertEqual(copia.nutrition_facts.count(), 1)

    def test_duplicar_nao_mexe_no_original(self):
        """O original some se a ação reaproveitar o objeto em vez de copiar."""
        self.admin.duplicar(self._requisicao(), Product.objects.filter(pk=self.produto.pk))

        original = Product.objects.get(pk=self.produto.pk)
        self.assertEqual(original.name, 'Whey')
        self.assertEqual(original.variants.count(), 2)
        self.assertEqual(Product.objects.count(), 2)

    def test_copia_nasce_desligada_e_sem_estoque(self):
        """Cópia pela metade não pode cair na vitrine, nem herdar unidades
        que estão na prateleira do produto original."""
        self.admin.duplicar(self._requisicao(), Product.objects.filter(pk=self.produto.pk))

        copia = Product.objects.get(name='Whey (cópia)')
        self.assertFalse(copia.is_active)
        self.assertEqual([v.stock_quantity for v in copia.variants.all()], [0, 0])

    def test_copia_mantem_os_precos(self):
        self.admin.duplicar(self._requisicao(), Product.objects.filter(pk=self.produto.pk))

        copia = Product.objects.get(name='Whey (cópia)')
        morango = copia.variants.get(flavor='Morango')
        self.assertEqual(morango.price, Decimal('120.00'))
        self.assertEqual(morango.promotional_price, Decimal('90.00'))

    def test_copia_ganha_slug_proprio(self):
        """Slug repetido quebraria no UNIQUE do banco."""
        self.admin.duplicar(self._requisicao(), Product.objects.filter(pk=self.produto.pk))

        copia = Product.objects.get(name='Whey (cópia)')
        self.assertNotEqual(copia.slug, self.produto.slug)
        self.assertTrue(copia.slug)

    # ---------- remoção ----------

    def test_produto_vendido_nao_pode_ser_apagado(self):
        self._vender(self.produto)
        request = self._requisicao()

        self.assertFalse(self.admin.has_delete_permission(request, self.produto))

    def test_produto_nunca_vendido_pode_ser_apagado(self):
        request = self._requisicao()
        self.assertTrue(self.admin.has_delete_permission(request, self.produto))

    def test_remocao_em_massa_poupa_o_que_ja_foi_vendido(self):
        """Apaga o que dá e deixa o resto de pé, em vez de falhar inteira."""
        livre = criar_produto('Nunca vendido', self.max_t, self.categoria, [
            ('', 900, '50.00', None, 5),
        ])
        self._vender(self.produto)

        self.admin.delete_queryset(self._requisicao(), Product.objects.all())

        self.assertFalse(Product.objects.filter(pk=livre.pk).exists())
        self.assertTrue(Product.objects.filter(pk=self.produto.pk).exists())

    # ---------- ativar e desativar ----------

    def test_desativar_tira_da_loja_sem_apagar(self):
        self.admin.desativar(self._requisicao(), Product.objects.filter(pk=self.produto.pk))

        self.produto.refresh_from_db()
        self.assertFalse(self.produto.is_active)
        self.assertTrue(Product.objects.filter(pk=self.produto.pk).exists())

        resposta = self.client.get(reverse('product-list'))
        self.assertEqual(resposta.data['count'], 0)
