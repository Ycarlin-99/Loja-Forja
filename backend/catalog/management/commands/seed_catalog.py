"""Popula o banco com um catalogo de exemplo para desenvolvimento.

Cada produto traz suas variacoes (sabor e/ou tamanho). Produtos sem opcao de
sabor tambem tem uma variacao, so que unica: assim a loja trata "um sabor" e
"cinco sabores" pelo mesmo caminho.

O comando e idempotente: rodar de novo nao duplica nada, so cria o que faltar.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from catalog.models import Brand, Category, Product, ProductVariant

CATEGORIES = {
    'Proteínas': 'Whey, caseína, albumina e proteínas vegetais.',
    'Creatinas': 'Creatina monohidratada e formulações avançadas.',
    'Pré-treino': 'Suplementos para energia e foco antes do treino.',
    'Vitaminas e Minerais': 'Multivitamínicos e minerais essenciais.',
    'Aminoácidos': 'BCAA, glutamina e aminoácidos isolados.',
    'Carboidratos': 'Repositores de energia para treino e pós-treino.',
    'Termogênicos': 'Cafeína, L-carnitina e fórmulas termogênicas.',
    'Barras e Snacks': 'Barras de proteína e snacks para o dia a dia.',
    'Hipercalóricos': 'Massas para quem tem dificuldade de ganhar peso.',
}

BRANDS = [
    'Growth', 'Max Titanium', 'Integralmédica', 'Black Skull', 'Probiótica',
    'Darkness', 'Atlhetica Nutrition', 'Optimum Nutrition', 'Dux Nutrition',
    'New Millen', 'Nutrata', 'Vitafor',
]

P = Product.ProductType

# (nome, categoria, marca, tipo, [variacoes])
# Cada variacao: (sabor, peso_g, preco, preco_promocional, estoque)
PRODUCTS = [
    # ---------------- Proteínas ----------------
    ('Whey Protein Concentrado', 'Proteínas', 'Growth', P.PROTEIN, [
        ('Chocolate', 900, 129.90, None, 50),
        ('Chocolate', 1800, 239.90, None, 18),
        ('Baunilha', 900, 129.90, None, 42),
        ('Morango', 900, 129.90, 109.90, 28),
    ]),
    ('Whey Protein Isolado', 'Proteínas', 'Max Titanium', P.PROTEIN, [
        ('Morango', 900, 159.90, None, 30),
        ('Chocolate', 900, 159.90, None, 24),
        ('Baunilha', 900, 159.90, 139.90, 15),
    ]),
    ('Whey Protein 3W', 'Proteínas', 'Integralmédica', P.PROTEIN, [
        ('Coco', 900, 149.90, None, 20),
        ('Chocolate', 900, 149.90, None, 26),
    ]),
    ('Whey 100% Pure', 'Proteínas', 'Probiótica', P.PROTEIN, [
        ('Chocolate', 900, 139.90, None, 35),
    ]),
    ('Caseína Micelar', 'Proteínas', 'Atlhetica Nutrition', P.PROTEIN, [
        ('Chocolate', 900, 189.90, None, 12),
    ]),
    ('Albumina', 'Proteínas', 'Growth', P.PROTEIN, [
        ('Baunilha', 500, 44.90, None, 60),
        ('Chocolate', 500, 44.90, None, 55),
    ]),
    ('Proteína Vegana', 'Proteínas', 'Atlhetica Nutrition', P.PROTEIN, [
        ('Cacau', 837, 169.90, 149.90, 8),
    ]),
    ('Gold Standard Whey', 'Proteínas', 'Optimum Nutrition', P.PROTEIN, [
        ('Chocolate', 900, 269.90, None, 10),
        ('Baunilha', 900, 269.90, 239.90, 7),
    ]),
    ('Whey Protein Isolado', 'Proteínas', 'Dux Nutrition', P.PROTEIN, [
        ('Baunilha', 900, 179.90, None, 16),
    ]),
    ('Clear Whey', 'Proteínas', 'Vitafor', P.PROTEIN, [
        ('Limão', 600, 189.90, None, 9),
    ]),

    # ---------------- Creatinas ----------------
    ('Creatina Monohidratada', 'Creatinas', 'Growth', P.CREATINE, [
        ('', 150, 49.90, None, 80),
        ('', 300, 79.90, None, 100),
        ('', 1000, 219.90, 199.90, 22),
    ]),
    ('Creatina Monohidratada', 'Creatinas', 'Max Titanium', P.CREATINE, [
        ('', 300, 89.90, None, 55),
    ]),
    ('Creatina Monohidratada', 'Creatinas', 'Probiótica', P.CREATINE, [
        ('', 150, 49.90, None, 70),
    ]),
    ('Creatina Creapure', 'Creatinas', 'Atlhetica Nutrition', P.CREATINE, [
        ('', 300, 129.90, 109.90, 18),
    ]),
    ('Creatina HCL', 'Creatinas', 'Darkness', P.CREATINE, [
        ('', 150, 99.90, None, 0),
    ]),

    # ---------------- Pré-treino ----------------
    ('Pré-treino Explosion', 'Pré-treino', 'Black Skull', P.PRE_WORKOUT, [
        ('Tangerina', 150, 89.90, None, 40),
        ('Uva', 150, 89.90, None, 33),
        ('Limão', 150, 89.90, 74.90, 21),
    ]),
    ('Haze Dark', 'Pré-treino', 'Darkness', P.PRE_WORKOUT, [
        ('Frutas Vermelhas', 300, 159.90, None, 14),
    ]),
    ('Nitro Pump', 'Pré-treino', 'Growth', P.PRE_WORKOUT, [
        ('Laranja', 300, 119.90, 99.90, 26),
        ('Uva', 300, 119.90, None, 19),
    ]),
    ('Pré-treino Insane', 'Pré-treino', 'Max Titanium', P.PRE_WORKOUT, [
        ('Uva', 300, 139.90, None, 0),
    ]),
    ('Pré-treino Horus', 'Pré-treino', 'Nutrata', P.PRE_WORKOUT, [
        ('Uva', 300, 149.90, None, 12),
    ]),
    ('Beta Pump', 'Pré-treino', 'New Millen', P.PRE_WORKOUT, [
        ('Frutas Vermelhas', 300, 109.90, 89.90, 23),
    ]),

    # ---------------- Vitaminas e Minerais ----------------
    ('Multivitamínico Daily', 'Vitaminas e Minerais', 'Integralmédica', P.VITAMIN, [
        ('', None, 49.90, None, 60),
    ]),
    ('Vitamina D3 2000UI', 'Vitaminas e Minerais', 'Growth', P.VITAMIN, [
        ('', None, 39.90, None, 80),
    ]),
    ('Vitamina C 1000mg', 'Vitaminas e Minerais', 'Max Titanium', P.VITAMIN, [
        ('', None, 29.90, None, 95),
    ]),
    ('Ômega 3', 'Vitaminas e Minerais', 'Growth', P.VITAMIN, [
        ('', None, 59.90, 49.90, 45),
    ]),
    ('ZMA', 'Vitaminas e Minerais', 'Max Titanium', P.VITAMIN, [
        ('', None, 69.90, None, 30),
    ]),
    ('Magnésio Dimalato', 'Vitaminas e Minerais', 'Integralmédica', P.VITAMIN, [
        ('', None, 44.90, None, 38),
    ]),
    ('Multivitamínico A-Z', 'Vitaminas e Minerais', 'Vitafor', P.VITAMIN, [
        ('', None, 69.90, None, 29),
    ]),
    ('Vitamina B12', 'Vitaminas e Minerais', 'Growth', P.VITAMIN, [
        ('', None, 34.90, None, 73),
    ]),
    ('Colágeno Hidrolisado', 'Vitaminas e Minerais', 'Vitafor', P.VITAMIN, [
        ('Limão', 300, 89.90, 74.90, 20),
        ('Natural', 300, 89.90, None, 24),
    ]),

    # ---------------- Aminoácidos ----------------
    ('BCAA 2:1:1', 'Aminoácidos', 'Growth', P.AMINO_ACID, [
        ('Limão', 200, 69.90, None, 44),
        ('Uva', 200, 69.90, None, 39),
    ]),
    ('Glutamina', 'Aminoácidos', 'Max Titanium', P.AMINO_ACID, [
        ('', 300, 89.90, None, 25),
    ]),
    ('Beta-Alanina', 'Aminoácidos', 'Darkness', P.AMINO_ACID, [
        ('', 150, 79.90, 64.90, 17),
    ]),
    ('Arginina', 'Aminoácidos', 'Probiótica', P.AMINO_ACID, [
        ('', 120, 59.90, None, 22),
    ]),
    ('BCAA 4:1:1', 'Aminoácidos', 'New Millen', P.AMINO_ACID, [
        ('Laranja', 200, 79.90, None, 31),
    ]),
    ('Glutamina', 'Aminoácidos', 'Dux Nutrition', P.AMINO_ACID, [
        ('', 300, 99.90, None, 0),
    ]),
    ('Taurina', 'Aminoácidos', 'Growth', P.AMINO_ACID, [
        ('', 150, 44.90, None, 48),
    ]),

    # ---------------- Carboidratos ----------------
    ('Maltodextrina', 'Carboidratos', 'Growth', P.CARBOHYDRATE, [
        ('Laranja', 1000, 39.90, None, 65),
    ]),
    ('Dextrose', 'Carboidratos', 'Max Titanium', P.CARBOHYDRATE, [
        ('Natural', 1000, 44.90, None, 50),
    ]),
    ('Waxy Maize', 'Carboidratos', 'Integralmédica', P.CARBOHYDRATE, [
        ('Natural', 1000, 69.90, None, 19),
    ]),
    ('Palatinose', 'Carboidratos', 'Atlhetica Nutrition', P.CARBOHYDRATE, [
        ('Natural', 1000, 89.90, 79.90, 11),
    ]),

    # ---------------- Termogênicos ----------------
    ('Termogênico Burn', 'Termogênicos', 'Black Skull', P.THERMOGENIC, [
        ('', None, 79.90, None, 34),
    ]),
    ('Cafeína 420mg', 'Termogênicos', 'Growth', P.THERMOGENIC, [
        ('', None, 59.90, None, 52),
    ]),
    ('Termo Shred', 'Termogênicos', 'Darkness', P.THERMOGENIC, [
        ('', None, 119.90, 99.90, 13),
    ]),
    ('L-Carnitina Líquida', 'Termogênicos', 'Nutrata', P.THERMOGENIC, [
        ('Laranja', None, 69.90, None, 27),
    ]),

    # ---------------- Barras e Snacks ----------------
    ('Barra de Proteína', 'Barras e Snacks', 'Dux Nutrition', P.BAR, [
        ('Chocolate', 60, 12.90, None, 120),
        ('Coco', 60, 12.90, None, 95),
        ('Morango', 60, 12.90, 9.90, 110),
    ]),
    ('Barra de Proteína', 'Barras e Snacks', 'Nutrata', P.BAR, [
        ('Baunilha', 60, 14.90, 11.90, 78),
    ]),
    ('Whey Bar', 'Barras e Snacks', 'Probiótica', P.BAR, [
        ('Morango', 40, 9.90, None, 140),
    ]),
    ('Pasta de Amendoim', 'Barras e Snacks', 'Vitafor', P.BAR, [
        ('Chocolate', 1000, 39.90, None, 41),
        ('Natural', 1000, 34.90, None, 47),
    ]),

    # ---------------- Hipercalóricos ----------------
    ('Hipercalórico Massa', 'Hipercalóricos', 'Max Titanium', P.CARBOHYDRATE, [
        ('Chocolate', 3000, 139.90, None, 18),
        ('Baunilha', 3000, 139.90, None, 14),
    ]),
    ('Mass Gainer', 'Hipercalóricos', 'Optimum Nutrition', P.CARBOHYDRATE, [
        ('Chocolate', 3000, 229.90, 199.90, 6),
    ]),
]

DESCRIPTIONS = {
    P.PROTEIN: 'Proteína de alto valor biológico para apoiar ganho e manutenção de massa muscular.',
    P.CREATINE: 'Creatina para suporte à força e ao desempenho em treinos de alta intensidade.',
    P.PRE_WORKOUT: 'Fórmula pré-treino com cafeína e ativos para energia e foco.',
    P.VITAMIN: 'Suplemento vitamínico-mineral para complementar a alimentação diária.',
    P.AMINO_ACID: 'Aminoácidos para suporte à recuperação muscular.',
    P.CARBOHYDRATE: 'Carboidrato de reposição energética para antes, durante ou depois do treino.',
    P.THERMOGENIC: 'Fórmula termogênica com ativos que auxiliam o gasto energético.',
    P.BAR: 'Praticidade para levar na mochila e encaixar entre as refeições.',
}


class Command(BaseCommand):
    help = 'Popula o banco com categorias, marcas, produtos e variações de exemplo.'

    def handle(self, *args, **options):
        category_objs = {}
        for name, description in CATEGORIES.items():
            categoria, _ = Category.objects.get_or_create(
                name=name, defaults={'description': description}
            )
            category_objs[name] = categoria

        brand_objs = {}
        for name in BRANDS:
            marca, _ = Brand.objects.get_or_create(name=name)
            brand_objs[name] = marca

        produtos_criados = 0
        variacoes_criadas = 0

        for nome, categoria, marca, tipo, variacoes in PRODUCTS:
            produto, criado = Product.objects.get_or_create(
                name=nome,
                brand=brand_objs[marca],
                defaults={
                    'category': category_objs[categoria],
                    'product_type': tipo,
                    'description': DESCRIPTIONS.get(tipo, ''),
                },
            )
            if criado:
                produtos_criados += 1
                self._espalhar_data(produto, produtos_criados)

            for posicao, (sabor, peso, preco, promo, estoque) in enumerate(variacoes):
                _, nova = ProductVariant.objects.get_or_create(
                    product=produto,
                    flavor=sabor,
                    weight_grams=peso,
                    defaults={
                        'price': preco,
                        'promotional_price': promo,
                        'stock_quantity': estoque,
                        'position': posicao,
                    },
                )
                if nova:
                    variacoes_criadas += 1

        total_variacoes = sum(len(p[4]) for p in PRODUCTS)

        self.stdout.write(self.style.SUCCESS(
            f'Seed concluído: {len(category_objs)} categorias, {len(brand_objs)} marcas, '
            f'{produtos_criados} produtos criados (de {len(PRODUCTS)}), '
            f'{variacoes_criadas} variações criadas (de {total_variacoes}).'
        ))

    def _espalhar_data(self, produto, ordem):
        """Finge que o catálogo foi montado ao longo do tempo, não de uma vez.

        Sem isto, os 51 produtos nascem no mesmo segundo: o selo de lançamento
        acende em todos — e selo em tudo não informa nada — e ordenar por
        "Lançamentos" devolve uma ordem arbitrária.

        Os quatro primeiros ficam dentro da janela de lançamento; o resto
        recua uma semana por produto. `created_at` é auto_now_add, então só dá
        para mexer com update() depois de criado.
        """
        dias = 2 if ordem <= 4 else 40 + ordem * 7
        Product.objects.filter(pk=produto.pk).update(
            created_at=timezone.now() - timedelta(days=dias)
        )
