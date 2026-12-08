"""Testes do cálculo de preço à vista e parcelamento.

O que dói se quebrar em silêncio: anunciar "6x de R$ 12,96" e cobrar R$ 77,72,
ou mostrar um desconto na vitrine e outro no fechamento. Os dois são erro de
preço anunciado, não de layout.
"""
from decimal import Decimal

from django.test import SimpleTestCase, override_settings

from .precos import parcelamento, preco_a_vista, resumo


@override_settings(PIX_DISCOUNT_PERCENT='10')
class PrecoAVistaTests(SimpleTestCase):
    def test_aplica_o_percentual_configurado(self):
        self.assertEqual(preco_a_vista(Decimal('100.00')), Decimal('90.00'))

    def test_arredonda_para_o_centavo(self):
        # 69,95 - 10% = 62,955. Precisa virar um preço cobrável.
        self.assertEqual(preco_a_vista(Decimal('69.95')), Decimal('62.96'))

    @override_settings(PIX_DISCOUNT_PERCENT='0')
    def test_sem_desconto_configurado_nao_inventa_preco(self):
        """Zero desligado devolve None, não o mesmo valor.

        Devolver o próprio preço faria a tela mostrar duas vezes o mesmo
        número, um deles rotulado como desconto.
        """
        self.assertIsNone(preco_a_vista(Decimal('100.00')))


@override_settings(INSTALLMENTS_MAX=6, INSTALLMENTS_MIN_VALUE='20.00')
class ParcelamentoTests(SimpleTestCase):
    def test_divisao_exata(self):
        plano = parcelamento(Decimal('120.00'))
        self.assertEqual(plano['vezes'], 6)
        self.assertEqual(plano['valor'], Decimal('20.00'))
        self.assertEqual(plano['primeira'], Decimal('20.00'))

    def test_a_sobra_de_centavos_vai_na_primeira_parcela(self):
        """A soma das parcelas tem de fechar com o total.

        R$ 199,90 em 6x dá 33,3166... Arredondar a parcela para cima cobraria
        R$ 199,92 de quem viu R$ 199,90 na tela; para baixo, R$ 199,86 — e a
        loja perderia quatro centavos por pedido.
        """
        plano = parcelamento(Decimal('199.90'))
        self.assertEqual(plano['vezes'], 6)
        self.assertEqual(plano['valor'], Decimal('33.31'))
        self.assertEqual(plano['primeira'], Decimal('33.35'))

        soma = plano['primeira'] + plano['valor'] * (plano['vezes'] - 1)
        self.assertEqual(soma, Decimal('199.90'))

    def test_parcela_minima_reduz_o_numero_de_vezes(self):
        """R$ 70 não vira 6x de R$ 11,66: a parcela mínima é R$ 20."""
        plano = parcelamento(Decimal('70.00'))
        self.assertEqual(plano['vezes'], 3)
        self.assertGreaterEqual(plano['valor'], Decimal('20.00'))

    def test_valor_baixo_nao_parcela(self):
        self.assertIsNone(parcelamento(Decimal('30.00')))

    @override_settings(INSTALLMENTS_MAX=1)
    def test_recurso_desligado(self):
        self.assertIsNone(parcelamento(Decimal('500.00')))


@override_settings(
    PIX_DISCOUNT_PERCENT='10', INSTALLMENTS_MAX=6, INSTALLMENTS_MIN_VALUE='20.00'
)
class ResumoTests(SimpleTestCase):
    def test_valores_saem_como_texto_com_dois_decimais(self):
        """Decimal cru em JSON sai como 12.9 e o preço perde o centavo."""
        dados = resumo(Decimal('12.90'))
        self.assertEqual(dados['total'], '12.90')

    def test_bloco_completo(self):
        dados = resumo(Decimal('199.90'))
        self.assertEqual(dados['total'], '199.90')
        self.assertEqual(dados['a_vista'], '179.91')
        self.assertEqual(dados['desconto_a_vista_percentual'], 10)
        self.assertEqual(dados['parcelamento']['vezes'], 6)

    def test_sem_preco_nao_quebra(self):
        """Produto sem variação ativa não tem preço, e a API precisa responder."""
        self.assertIsNone(resumo(None))
