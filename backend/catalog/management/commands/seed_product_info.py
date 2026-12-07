"""Preenche modo de uso, ingredientes, advertências e tabela nutricional.

ATENÇÃO — OS DADOS AQUI SÃO ILUSTRATIVOS.

São valores típicos por *tipo* de suplemento, não os números reais dos produtos
das marcas citadas no catálogo. Servem para a página do produto ter conteúdo
durante o desenvolvimento, do mesmo jeito que `seed_product_images` desenha
potes no lugar de fotos.

Antes de usar a loja para valer, substitua pelos dados do rótulo de cada
produto — pelo admin ou trocando este arquivo. Publicar tabela nutricional
inventada é informar errado quem compra.

Uso:
    python manage.py seed_product_info
    python manage.py seed_product_info --force   # sobrescreve o que já existe
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import NutritionFact, Product

P = Product.ProductType

AVISO_PADRAO = (
    'Este produto não substitui uma alimentação equilibrada e seu consumo deve '
    'ser orientado por nutricionista ou médico. Não exceder a recomendação '
    'diária de consumo. Mantenha fora do alcance de crianças.'
)
AVISO_CAFEINA = (
    'Contém cafeína. Não é recomendado para gestantes, lactantes, crianças, '
    'idosos e pessoas sensíveis à cafeína ou com problemas cardíacos. Evite o '
    'consumo próximo ao horário de dormir. ' + AVISO_PADRAO
)

# porcao exibida, porcao em gramas, modo de uso, ingredientes, advertencia,
# [(nutriente, quantidade, %VD)]
PERFIS = {
    P.PROTEIN: (
        '30 g (1 scoop)', 30,
        'Dilua 1 porção (30 g) em 200 ml de água ou leite gelado e misture até '
        'dissolver. Consumir preferencialmente após o treino ou conforme '
        'orientação de nutricionista.',
        'Proteína concentrada do soro do leite, cacau em pó, aromatizante, '
        'espessante goma xantana e edulcorante sucralose.',
        'Contém derivados de leite e soja. ' + AVISO_PADRAO,
        [
            ('Valor energético', '120 kcal', '6%'),
            ('Carboidratos', '3,0 g', '1%'),
            ('Proteínas', '24 g', '48%'),
            ('Gorduras totais', '1,5 g', '3%'),
            ('Gorduras saturadas', '0,8 g', '4%'),
            ('Sódio', '60 mg', '3%'),
        ],
    ),
    P.CREATINE: (
        '3 g (1 colher medida)', 3,
        'Consumir 1 porção (3 g) ao dia, diluída em água ou suco, em qualquer '
        'horário. O uso contínuo é mais importante que o horário.',
        'Creatina monoidratada.',
        AVISO_PADRAO,
        [
            ('Valor energético', '0 kcal', '0%'),
            ('Creatina monoidratada', '3,0 g', '**'),
        ],
    ),
    P.PRE_WORKOUT: (
        '10 g (1 dose)', 10,
        'Dilua 1 porção (10 g) em 300 ml de água e consuma de 20 a 30 minutos '
        'antes do treino. Comece com meia dose para avaliar sua tolerância.',
        'Beta-alanina, cafeína anidra, taurina, acidulante ácido cítrico, '
        'aromatizante e edulcorante sucralose.',
        AVISO_CAFEINA,
        [
            ('Valor energético', '25 kcal', '1%'),
            ('Carboidratos', '5,0 g', '2%'),
            ('Beta-alanina', '2,0 g', '**'),
            ('Cafeína', '200 mg', '**'),
            ('Taurina', '1,0 g', '**'),
        ],
    ),
    P.VITAMIN: (
        '1 cápsula', None,
        'Consumir 1 cápsula ao dia, preferencialmente junto a uma refeição, '
        'com água.',
        'Vitaminas, minerais, agente de revestimento gelatina e antiumectante '
        'estearato de magnésio.',
        AVISO_PADRAO,
        [
            ('Valor energético', '0 kcal', '0%'),
            ('Vitamina A', '600 mcg', '100%'),
            ('Vitamina C', '45 mg', '100%'),
            ('Vitamina D', '5 mcg', '100%'),
            ('Vitamina E', '10 mg', '100%'),
            ('Zinco', '7 mg', '100%'),
        ],
    ),
    P.AMINO_ACID: (
        '5 g (1 colher medida)', 5,
        'Dilua 1 porção (5 g) em 200 ml de água. Pode ser consumido antes, '
        'durante ou após o treino.',
        'L-leucina, L-isoleucina, L-valina, acidulante ácido cítrico, '
        'aromatizante e edulcorante sucralose.',
        AVISO_PADRAO,
        [
            ('Valor energético', '20 kcal', '1%'),
            ('Proteínas', '5,0 g', '10%'),
            ('L-Leucina', '2,5 g', '**'),
            ('L-Isoleucina', '1,25 g', '**'),
            ('L-Valina', '1,25 g', '**'),
        ],
    ),
    P.CARBOHYDRATE: (
        '30 g (2 colheres de sopa)', 30,
        'Dilua 1 porção (30 g) em 200 ml de água ou suco. Pode ser consumido '
        'antes, durante ou após o treino, conforme a intensidade.',
        'Maltodextrina, aromatizante e corante natural.',
        AVISO_PADRAO,
        [
            ('Valor energético', '115 kcal', '6%'),
            ('Carboidratos', '29 g', '10%'),
            ('Proteínas', '0 g', '0%'),
            ('Gorduras totais', '0 g', '0%'),
            ('Sódio', '10 mg', '0%'),
        ],
    ),
    P.THERMOGENIC: (
        '1 cápsula', None,
        'Consumir 1 cápsula ao dia, pela manhã ou antes do treino. Não '
        'consumir à noite.',
        'Cafeína anidra, extrato de chá verde, L-carnitina e agente de '
        'revestimento gelatina.',
        AVISO_CAFEINA,
        [
            ('Valor energético', '0 kcal', '0%'),
            ('Cafeína anidra', '210 mg', '**'),
            ('Extrato de chá verde', '150 mg', '**'),
            ('L-Carnitina', '100 mg', '**'),
        ],
    ),
    P.BAR: (
        '1 unidade', None,
        'Consumir 1 unidade ao dia, como lanche entre as refeições ou após o '
        'treino.',
        'Proteína isolada do soro do leite, xarope de glicose, cacau, '
        'castanhas, fibras e edulcorante sucralose.',
        'Contém derivados de leite, castanhas e pode conter traços de '
        'amendoim. ' + AVISO_PADRAO,
        [
            ('Valor energético', '210 kcal', '11%'),
            ('Carboidratos', '22 g', '7%'),
            ('Proteínas', '20 g', '40%'),
            ('Gorduras totais', '5,0 g', '9%'),
            ('Fibra alimentar', '6,0 g', '24%'),
            ('Sódio', '180 mg', '8%'),
        ],
    ),
}


class Command(BaseCommand):
    help = 'Preenche informações de rótulo (ilustrativas) nos produtos de exemplo.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force', action='store_true',
            help='Sobrescreve produtos que já têm informações preenchidas.',
        )

    def handle(self, *args, **options):
        force = options['force']
        preenchidos, ignorados, sem_perfil = 0, 0, 0

        for produto in Product.objects.all():
            perfil = PERFIS.get(produto.product_type)
            if perfil is None:
                sem_perfil += 1
                continue

            ja_tem = bool(produto.usage_instructions) or produto.nutrition_facts.exists()
            if ja_tem and not force:
                ignorados += 1
                continue

            porcao, gramas, uso, ingredientes, aviso, tabela = perfil

            with transaction.atomic():
                produto.serving_size = porcao
                produto.serving_grams = gramas
                produto.usage_instructions = uso
                produto.ingredients = ingredientes
                produto.warnings = aviso
                produto.save(update_fields=[
                    'serving_size', 'serving_grams', 'usage_instructions',
                    'ingredients', 'warnings',
                ])

                # Recria a tabela inteira: atualizar linha a linha deixaria
                # sobras de um perfil antigo se o tipo do produto mudasse.
                produto.nutrition_facts.all().delete()
                NutritionFact.objects.bulk_create([
                    NutritionFact(
                        product=produto, name=nome, amount=qtd,
                        daily_value=vd, position=i,
                    )
                    for i, (nome, qtd, vd) in enumerate(tabela)
                ])

            preenchidos += 1

        mensagem = f'Informações preenchidas: {preenchidos}.'
        if ignorados:
            mensagem += f' Ignorados (já tinham): {ignorados}. Use --force para refazer.'
        if sem_perfil:
            mensagem += f' Sem perfil para o tipo: {sem_perfil}.'
        self.stdout.write(self.style.SUCCESS(mensagem))
        self.stdout.write(self.style.WARNING(
            'Lembrete: estes são valores ILUSTRATIVOS por tipo de suplemento, '
            'não os dados reais dos produtos. Troque pelos do rótulo antes de '
            'usar a loja para valer.'
        ))
