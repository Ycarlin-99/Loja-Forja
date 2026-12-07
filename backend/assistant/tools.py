"""Ferramentas que o assistente pode chamar durante a conversa.

O assistente nao recebe o catalogo inteiro no prompt: ele chama a busca abaixo
quando precisa falar de produto, preco ou disponibilidade. Isso mantem a
resposta colada no estoque real e e o que impede o modelo de inventar um
produto que a loja nao vende.

A consulta de pedidos segue a mesma ideia, com um cuidado a mais: o modelo
nao escolhe de quem e o pedido. O usuario vem da requisicao autenticada e e
amarrado a consulta aqui no servidor.
"""
from decimal import Decimal, InvalidOperation
from functools import partial

from django.db.models import Min, Prefetch, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from catalog.models import Product, ProductVariant
from orders.models import Order

LIMITE_RESULTADOS = 6

TIPOS_VALIDOS = {valor for valor, _ in Product.ProductType.choices}

BUSCAR_PRODUTOS = {
    'name': 'buscar_produtos',
    'description': (
        'Busca produtos no catalogo da Loja Forja. Use sempre que a pessoa pedir '
        'recomendacao, preco, disponibilidade, sabor ou comparacao de produtos. '
        'Retorna no maximo 6 produtos ativos, do mais barato ao mais caro. Cada '
        'produto traz a lista de sabores/tamanhos disponiveis, cada um com seu '
        'preco e estoque proprios.'
    ),
    # strict garante que os argumentos chegam exatamente neste formato.
    # Com strict toda propriedade precisa estar em required, por isso os
    # filtros opcionais aceitam null em vez de serem omitidos.
    'strict': True,
    'input_schema': {
        'type': 'object',
        'properties': {
            'termo': {
                'type': ['string', 'null'],
                'description': (
                    'Texto livre: nome, marca, sabor ou objetivo. '
                    'Use null para nao filtrar por texto.'
                ),
            },
            'tipo': {
                'type': ['string', 'null'],
                'description': (
                    'Tipo do suplemento. Valores aceitos: protein, creatine, '
                    'pre_workout, vitamin, amino_acid, carbohydrate, thermogenic, '
                    'bar, other. Use null para nao filtrar por tipo.'
                ),
            },
            'preco_maximo': {
                'type': ['number', 'null'],
                'description': 'Teto de preco em reais. Use null para nao limitar o preco.',
            },
        },
        'required': ['termo', 'tipo', 'preco_maximo'],
        'additionalProperties': False,
    },
}

DETALHES_DO_PRODUTO = {
    'name': 'detalhes_do_produto',
    'description': (
        'Traz a ficha completa de UM produto: modo de uso, ingredientes, '
        'advertências, porção e tabela nutricional. Use quando a pessoa '
        'perguntar como tomar, o que tem na composição, se contém algum '
        'alérgeno, quantas doses rende ou qualquer valor nutricional. '
        'Pegue o link em buscar_produtos e passe só a parte final dele.'
    ),
    'strict': True,
    'input_schema': {
        'type': 'object',
        'properties': {
            'slug': {
                'type': 'string',
                'description': (
                    'Identificador do produto, a parte final do link. '
                    'Em /produtos/whey-protein-concentrado, o slug é '
                    'whey-protein-concentrado.'
                ),
            },
        },
        'required': ['slug'],
        'additionalProperties': False,
    },
}


def detalhes_do_produto(slug):
    """Ficha de rótulo de um produto.

    Fica numa ferramenta separada de proposito: enfiar tabela nutricional e
    ingredientes em cada resultado de busca encheria o prompt com texto que
    quase nunca e usado. Aqui o modelo pede so quando precisa.
    """
    produto = (
        Product.objects.filter(is_active=True, slug=slug)
        .select_related('brand', 'category')
        .prefetch_related('nutrition_facts', 'variants')
        .first()
    )
    if produto is None:
        return {'encontrado': False, 'aviso': f'Nenhum produto com o slug "{slug}".'}

    return {
        'encontrado': True,
        'nome': produto.name,
        'marca': produto.brand.name,
        'descricao': produto.description or None,
        'porcao': produto.serving_size or None,
        'modo_de_uso': produto.usage_instructions or None,
        'ingredientes': produto.ingredients or None,
        'advertencias': produto.warnings or None,
        'tabela_nutricional': [
            {'nutriente': f.name, 'quantidade': f.amount, 'vd': f.daily_value or None}
            for f in produto.nutrition_facts.all()
        ],
        'tamanhos': [
            {
                'opcao': v.label,
                'rende_doses': v.servings,
                'preco': f'{v.current_price:.2f}',
                'estoque': v.stock_quantity,
            }
            for v in produto.variants.all()
            if v.is_active
        ],
        'link': f'/produtos/{produto.slug}',
    }


LIMITE_PEDIDOS = 5

CONSULTAR_PEDIDOS = {
    'name': 'consultar_meus_pedidos',
    'description': (
        'Consulta os pedidos da pessoa que esta conversando. Use quando ela '
        'perguntar sobre um pedido, o status de uma compra, se o pagamento foi '
        'aprovado ou o que ela comprou. Devolve os 5 pedidos mais recentes, do '
        'mais novo para o mais antigo. Se a pessoa nao estiver logada, a '
        'ferramenta avisa e nao retorna nada.'
    ),
    'strict': True,
    'input_schema': {
        'type': 'object',
        'properties': {
            # Nao existe parametro de "usuario" de proposito: quem pergunta e
            # definido pela sessao autenticada, nunca pelo modelo. Assim nenhuma
            # instrucao na conversa consegue pedir o pedido de outra pessoa.
            'numero': {
                'type': ['integer', 'null'],
                'description': (
                    'Numero de um pedido especifico para detalhar. Use null '
                    'para listar os pedidos recentes.'
                ),
            },
        },
        'required': ['numero'],
        'additionalProperties': False,
    },
}

# Ferramentas que devolvem produtos para o frontend mostrar como atalho.
FERRAMENTAS_COM_PRODUTOS = {'buscar_produtos'}


def buscar_produtos(termo=None, tipo=None, preco_maximo=None):
    """Executa a busca no catalogo e devolve uma lista de dicionarios."""
    ativas = ProductVariant.objects.filter(is_active=True)

    # O preco vive na variacao, entao o "a partir de" de cada produto e o menor
    # preco vigente entre as suas variacoes ativas. Coalesce resolve a promocao
    # em SQL para que o teto de preco e a ordenacao usem o valor que a pessoa
    # realmente paga, e nao o preco cheio.
    produtos = (
        Product.objects.filter(is_active=True, variants__is_active=True)
        .select_related('brand', 'category')
        .prefetch_related(Prefetch('variants', queryset=ativas))
        .annotate(
            preco_atual=Min(
                Coalesce('variants__promotional_price', 'variants__price'),
                filter=Q(variants__is_active=True),
            )
        )
        .distinct()
    )

    if termo:
        produtos = produtos.filter(
            Q(name__icontains=termo)
            | Q(description__icontains=termo)
            | Q(variants__flavor__icontains=termo)
            | Q(brand__name__icontains=termo)
            | Q(category__name__icontains=termo)
        ).distinct()

    if tipo in TIPOS_VALIDOS:
        produtos = produtos.filter(product_type=tipo)

    if preco_maximo is not None:
        try:
            produtos = produtos.filter(preco_atual__lte=Decimal(str(preco_maximo)))
        except (InvalidOperation, TypeError, ValueError):
            pass

    return [_resumir(produto) for produto in produtos.order_by('preco_atual')[:LIMITE_RESULTADOS]]


def _resumir(produto):
    """Campos que o assistente precisa, e so eles, para o prompt nao inflar."""
    variacoes = list(produto.variants.all())
    precos = [v.current_price for v in variacoes]

    return {
        'nome': produto.name,
        'marca': produto.brand.name,
        'categoria': produto.category.name,
        'preco_a_partir_de': f'{min(precos):.2f}' if precos else None,
        'preco_ate': f'{max(precos):.2f}' if precos and max(precos) != min(precos) else None,
        'opcoes': [
            {
                'sabor': v.flavor or None,
                'peso_g': v.weight_grams,
                'preco': f'{v.current_price:.2f}',
                'em_promocao': v.is_on_sale,
                'preco_sem_desconto': f'{v.price:.2f}' if v.is_on_sale else None,
                'estoque': v.stock_quantity,
            }
            for v in variacoes
        ],
        'em_estoque': any(v.stock_quantity > 0 for v in variacoes),
        'link': f'/produtos/{produto.slug}',
    }


def consultar_meus_pedidos(usuario, numero=None):
    """Pedidos do usuario autenticado. `usuario` vem do servidor, nao do modelo."""
    if usuario is None or not usuario.is_authenticated:
        return {
            'logado': False,
            'aviso': (
                'A pessoa nao esta logada, entao nao da para ver os pedidos dela. '
                'Peca para ela entrar em /login e perguntar de novo.'
            ),
        }

    pedidos = (
        Order.objects.filter(customer__user=usuario)
        .select_related('address')
        .prefetch_related('items')
        .order_by('-created_at')
    )

    if numero is not None:
        # O filtro por usuario continua aplicado: pedir o numero de outra
        # pessoa simplesmente nao encontra nada.
        pedidos = pedidos.filter(pk=numero)
        if not pedidos.exists():
            return {
                'logado': True,
                'encontrados': 0,
                'aviso': f'Nenhum pedido numero {numero} nesta conta.',
            }

    lista = [_resumir_pedido(p) for p in pedidos[:LIMITE_PEDIDOS]]
    if not lista:
        return {
            'logado': True,
            'encontrados': 0,
            'aviso': 'Esta conta ainda nao tem nenhum pedido.',
        }
    return {'logado': True, 'encontrados': len(lista), 'pedidos': lista}


def _resumir_pedido(pedido):
    pagamento = getattr(pedido, 'payment', None)
    return {
        'numero': pedido.id,
        'status': pedido.get_status_display(),
        'total': f'{pedido.total_amount:.2f}',
        'feito_em': timezone.localtime(pedido.created_at).strftime('%d/%m/%Y às %H:%M'),
        'itens': [
            {
                'produto': item.product_name,
                'opcao': item.variant_label,
                'quantidade': item.quantity,
                'preco_unitario': f'{item.unit_price:.2f}',
            }
            for item in pedido.items.all()
        ],
        # So cidade e estado: o assistente nao precisa do endereco completo
        # para ajudar, e quanto menos dado pessoal sai daqui, melhor.
        'entrega_para': f'{pedido.address.city}/{pedido.address.state}',
        'pagamento': (
            {'situacao': pagamento.get_status_display(), 'meio': pagamento.provider}
            if pagamento
            else None
        ),
    }


def ferramentas_para(usuario):
    """Lista de ferramentas enviada ao modelo nesta conversa."""
    return [BUSCAR_PRODUTOS, DETALHES_DO_PRODUTO, CONSULTAR_PEDIDOS]


def executores_para(usuario):
    """Mapa nome -> funcao, com o usuario ja amarrado onde faz falta."""
    return {
        'buscar_produtos': buscar_produtos,
        'detalhes_do_produto': detalhes_do_produto,
        'consultar_meus_pedidos': partial(consultar_meus_pedidos, usuario),
    }
