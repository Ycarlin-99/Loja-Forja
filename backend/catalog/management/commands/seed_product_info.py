"""Preenche as informações de rótulo e os destaques de cada produto.

ATENÇÃO — OS DADOS AQUI SÃO ILUSTRATIVOS.

São valores típicos por *tipo* de suplemento, não os números reais dos produtos
das marcas citadas no catálogo. Servem para a página do produto ter conteúdo
durante o desenvolvimento, do mesmo jeito que `seed_product_images` desenha
potes no lugar de fotos.

Antes de usar a loja para valer, substitua pelos dados do rótulo de cada
produto — pelo admin ou trocando este arquivo. Publicar tabela nutricional
inventada é informar errado quem compra.

Os destaques foram escritos de propósito sem promessa de resultado: dizem o que
o produto *tem* e como se prepara, não o que ele faz em quem toma. Alegação de
efeito em suplemento é assunto da ANVISA e só o rótulo aprovado pode fazer.

Uso:
    python manage.py seed_product_info
    python manage.py seed_product_info --force   # sobrescreve o que já existe
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import NutritionFact, Product, ProductHighlight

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

CONSERVACAO_PO = (
    'Conservar em local seco, ao abrigo da luz, do calor e da umidade. Após '
    'aberto, consumir em até 60 dias e manter a embalagem bem fechada.'
)
CONSERVACAO_CAPSULA = (
    'Conservar em local seco, ao abrigo da luz e do calor. Manter o frasco '
    'bem fechado após o uso.'
)
SEM_GLUTEN = 'NÃO CONTÉM GLÚTEN.'

# Um dicionario por tipo de suplemento. Era uma tupla de seis posicoes; virou
# dicionario quando passou de dez campos - tupla longa obriga a contar virgulas
# para saber qual campo e qual.
PERFIS = {
    P.PROTEIN: {
        'porcao': '30 g (1 scoop)',
        'gramas': 30,
        'uso': 'Dilua 1 porção (30 g) em 200 ml de água ou leite gelado e '
               'misture até dissolver. Consumir preferencialmente após o '
               'treino ou conforme orientação de nutricionista.',
        'ingredientes': 'Proteína concentrada do soro do leite, cacau em pó, '
                        'aromatizante, espessante goma xantana e edulcorante '
                        'sucralose.',
        'alergicos': 'CONTÉM DERIVADOS DE LEITE E SOJA. CONTÉM LACTOSE. '
                     + SEM_GLUTEN,
        'aviso': AVISO_PADRAO,
        'conservacao': CONSERVACAO_PO,
        'idade': 'Maiores de 9 anos.',
        'destaques': [
            ('24 g de proteína por porção',
             'Alto teor de proteínas para compor o consumo do dia.'),
            ('Preparo em 200 ml',
             'Dissolve em água ou leite, de preferência gelado.'),
            ('Serve em receitas',
             'Além do shake, entra em panqueca, mingau e vitamina.'),
        ],
        'tabela': [
            ('Valor energético', '120 kcal', '6%'),
            ('Carboidratos', '3,0 g', '1%'),
            ('Proteínas', '24 g', '48%'),
            ('Gorduras totais', '1,5 g', '3%'),
            ('Gorduras saturadas', '0,8 g', '4%'),
            ('Sódio', '60 mg', '3%'),
        ],
    },
    P.CREATINE: {
        'porcao': '3 g (1 colher medida)',
        'gramas': 3,
        'uso': 'Consumir 1 porção (3 g) ao dia, diluída em água ou suco, em '
               'qualquer horário. O uso contínuo é mais importante que o '
               'horário.',
        'ingredientes': 'Creatina monoidratada.',
        'alergicos': SEM_GLUTEN,
        'aviso': AVISO_PADRAO,
        'conservacao': CONSERVACAO_PO,
        'idade': 'Maiores de 19 anos.',
        'destaques': [
            ('3 g por dose',
             'A dose diária que os rótulos da categoria trazem.'),
            ('Ingrediente único',
             'Só creatina monoidratada, sem sabor nem aditivo.'),
            ('Dilui em qualquer horário',
             'Em água, suco ou junto de outro suplemento.'),
        ],
        'tabela': [
            ('Valor energético', '0 kcal', '0%'),
            ('Creatina monoidratada', '3,0 g', '**'),
        ],
    },
    P.PRE_WORKOUT: {
        'porcao': '10 g (1 dose)',
        'gramas': 10,
        'uso': 'Dilua 1 porção (10 g) em 300 ml de água e consuma de 20 a 30 '
               'minutos antes do treino. Comece com meia dose para avaliar '
               'sua tolerância.',
        'ingredientes': 'Beta-alanina, cafeína anidra, taurina, acidulante '
                        'ácido cítrico, aromatizante e edulcorante sucralose.',
        'alergicos': SEM_GLUTEN,
        'aviso': AVISO_CAFEINA,
        'conservacao': CONSERVACAO_PO,
        'idade': 'Maiores de 19 anos.',
        'destaques': [
            ('200 mg de cafeína por dose',
             'Perto do que há em duas xícaras de café coado.'),
            ('20 a 30 minutos antes',
             'O tempo de preparo que o rótulo indica.'),
            ('Comece com meia dose',
             'Dá para avaliar a tolerância antes de ir à dose cheia.'),
        ],
        'tabela': [
            ('Valor energético', '25 kcal', '1%'),
            ('Carboidratos', '5,0 g', '2%'),
            ('Beta-alanina', '2,0 g', '**'),
            ('Cafeína', '200 mg', '**'),
            ('Taurina', '1,0 g', '**'),
        ],
    },
    P.VITAMIN: {
        'porcao': '1 cápsula',
        'gramas': None,
        'uso': 'Consumir 1 cápsula ao dia, preferencialmente junto a uma '
               'refeição, com água.',
        'ingredientes': 'Vitaminas, minerais, agente de revestimento gelatina '
                        'e antiumectante estearato de magnésio.',
        'alergicos': SEM_GLUTEN,
        'aviso': AVISO_PADRAO,
        'conservacao': CONSERVACAO_CAPSULA,
        'idade': 'Maiores de 19 anos.',
        'destaques': [
            ('1 cápsula ao dia',
             'Dose única, junto de uma refeição.'),
            ('Cinco nutrientes a 100% do VD',
             'Vitaminas A, C, D, E e zinco na porção.'),
            ('Sem preparo',
             'Não precisa de coqueteleira nem de medida.'),
        ],
        'tabela': [
            ('Valor energético', '0 kcal', '0%'),
            ('Vitamina A', '600 mcg', '100%'),
            ('Vitamina C', '45 mg', '100%'),
            ('Vitamina D', '5 mcg', '100%'),
            ('Vitamina E', '10 mg', '100%'),
            ('Zinco', '7 mg', '100%'),
        ],
    },
    P.AMINO_ACID: {
        'porcao': '5 g (1 colher medida)',
        'gramas': 5,
        'uso': 'Dilua 1 porção (5 g) em 200 ml de água. Pode ser consumido '
               'antes, durante ou após o treino.',
        'ingredientes': 'L-leucina, L-isoleucina, L-valina, acidulante ácido '
                        'cítrico, aromatizante e edulcorante sucralose.',
        'alergicos': SEM_GLUTEN,
        'aviso': AVISO_PADRAO,
        'conservacao': CONSERVACAO_PO,
        'idade': 'Maiores de 19 anos.',
        'destaques': [
            ('5 g de aminoácidos por dose',
             'Leucina, isoleucina e valina na proporção 2:1:1.'),
            ('Dissolve em 200 ml',
             'Vai na garrafinha e acompanha o treino.'),
            ('Qualquer momento do dia',
             'Antes, durante ou depois da sessão.'),
        ],
        'tabela': [
            ('Valor energético', '20 kcal', '1%'),
            ('Proteínas', '5,0 g', '10%'),
            ('L-Leucina', '2,5 g', '**'),
            ('L-Isoleucina', '1,25 g', '**'),
            ('L-Valina', '1,25 g', '**'),
        ],
    },
    P.CARBOHYDRATE: {
        'porcao': '30 g (2 colheres de sopa)',
        'gramas': 30,
        'uso': 'Dilua 1 porção (30 g) em 200 ml de água ou suco. Pode ser '
               'consumido antes, durante ou após o treino, conforme a '
               'intensidade.',
        'ingredientes': 'Maltodextrina, aromatizante e corante natural.',
        'alergicos': SEM_GLUTEN,
        'aviso': AVISO_PADRAO,
        'conservacao': CONSERVACAO_PO,
        'idade': 'Maiores de 9 anos.',
        'destaques': [
            ('29 g de carboidrato por porção',
             'Maltodextrina como fonte principal.'),
            ('Dissolve sem grumo',
             'Em água ou suco, mexendo com a própria garrafa.'),
            ('Pensado para treino longo',
             'A quantidade acompanha a intensidade da sessão.'),
        ],
        'tabela': [
            ('Valor energético', '115 kcal', '6%'),
            ('Carboidratos', '29 g', '10%'),
            ('Proteínas', '0 g', '0%'),
            ('Gorduras totais', '0 g', '0%'),
            ('Sódio', '10 mg', '0%'),
        ],
    },
    P.THERMOGENIC: {
        'porcao': '1 cápsula',
        'gramas': None,
        'uso': 'Consumir 1 cápsula ao dia, pela manhã ou antes do treino. Não '
               'consumir à noite.',
        'ingredientes': 'Cafeína anidra, extrato de chá verde, L-carnitina e '
                        'agente de revestimento gelatina.',
        'alergicos': SEM_GLUTEN,
        'aviso': AVISO_CAFEINA,
        'conservacao': CONSERVACAO_CAPSULA,
        'idade': 'Maiores de 19 anos.',
        'destaques': [
            ('210 mg de cafeína por cápsula',
             'Com extrato de chá verde e L-carnitina na formulação.'),
            ('Uma cápsula ao dia',
             'Pela manhã ou antes do treino.'),
            ('Não consumir à noite',
             'A cafeína pode atrapalhar o sono.'),
        ],
        'tabela': [
            ('Valor energético', '0 kcal', '0%'),
            ('Cafeína anidra', '210 mg', '**'),
            ('Extrato de chá verde', '150 mg', '**'),
            ('L-Carnitina', '100 mg', '**'),
        ],
    },
    P.BAR: {
        'porcao': '1 unidade',
        'gramas': None,
        'uso': 'Consumir 1 unidade ao dia, como lanche entre as refeições ou '
               'após o treino.',
        'ingredientes': 'Proteína isolada do soro do leite, xarope de glicose, '
                        'cacau, castanhas, fibras e edulcorante sucralose.',
        'alergicos': 'CONTÉM DERIVADOS DE LEITE, CASTANHAS E SOJA. PODE CONTER '
                     'TRAÇOS DE AMENDOIM. CONTÉM GLÚTEN.',
        'aviso': AVISO_PADRAO,
        'conservacao': 'Conservar em local seco e fresco, ao abrigo da luz '
                       'solar direta. Não refrigerar.',
        'idade': 'Maiores de 9 anos.',
        'destaques': [
            ('20 g de proteína por unidade',
             'Na forma de barra, sem preparo nenhum.'),
            ('6 g de fibras',
             'Equivale a 24% do valor diário de fibra alimentar.'),
            ('Cabe na mochila',
             'Lanche entre refeições sem coqueteleira nem geladeira.'),
        ],
        'tabela': [
            ('Valor energético', '210 kcal', '11%'),
            ('Carboidratos', '22 g', '7%'),
            ('Proteínas', '20 g', '40%'),
            ('Gorduras totais', '5,0 g', '9%'),
            ('Fibra alimentar', '6,0 g', '24%'),
            ('Sódio', '180 mg', '8%'),
        ],
    },
}

CAMPOS_DE_ROTULO = [
    'serving_size', 'serving_grams', 'usage_instructions', 'ingredients',
    'allergens', 'warnings', 'storage_instructions', 'age_group',
]


class Command(BaseCommand):
    help = 'Preenche informações de rótulo e destaques (ilustrativos) nos produtos.'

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

            with transaction.atomic():
                produto.serving_size = perfil['porcao']
                produto.serving_grams = perfil['gramas']
                produto.usage_instructions = perfil['uso']
                produto.ingredients = perfil['ingredientes']
                produto.allergens = perfil['alergicos']
                produto.warnings = perfil['aviso']
                produto.storage_instructions = perfil['conservacao']
                produto.age_group = perfil['idade']
                produto.save(update_fields=CAMPOS_DE_ROTULO)

                # Recria tabela e destaques por inteiro: atualizar linha a
                # linha deixaria sobras de um perfil antigo se o tipo do
                # produto mudasse.
                produto.nutrition_facts.all().delete()
                NutritionFact.objects.bulk_create([
                    NutritionFact(
                        product=produto, name=nome, amount=qtd,
                        daily_value=vd, position=i,
                    )
                    for i, (nome, qtd, vd) in enumerate(perfil['tabela'])
                ])

                produto.highlights.all().delete()
                ProductHighlight.objects.bulk_create([
                    ProductHighlight(
                        product=produto, title=titulo, text=texto, position=i,
                    )
                    for i, (titulo, texto) in enumerate(perfil['destaques'])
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
