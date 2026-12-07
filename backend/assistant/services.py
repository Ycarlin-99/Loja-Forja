"""Conversa com o Claude e executa o loop de ferramentas.

A chave da API fica so aqui, no servidor. O frontend nunca fala com a
Anthropic: ele fala com /api/assistant/chat/, que e deste projeto. Se a chave
fosse para o React, o Vite a empacotaria em texto puro no bundle publico e
qualquer visitante poderia gastar a cota da loja.
"""
import json
import logging

import anthropic
from django.conf import settings

logger = logging.getLogger(__name__)

MODELO = 'claude-opus-5-5'
MAX_TOKENS = 8192
# O assistente responde perguntas de loja; esforco baixo mantem a resposta
# rapida e barata. Suba para 'medium' se as recomendacoes ficarem rasas.
ESFORCO = 'low'
# Cada volta e uma ida ao modelo. Uma busca costuma resolver; o limite existe
# para a requisicao nao girar indefinidamente se o modelo insistir na ferramenta.
MAX_VOLTAS = 5

SYSTEM_PROMPT = """Voce e o assistente virtual da Loja Forja, uma loja online brasileira
de suplementos. Voce e uma inteligencia artificial, nao uma pessoa: se perguntarem,
diga isso com naturalidade, sem rodeio e sem se desculpar.

Voce faz tres coisas:

1. AJUDA A ESCOLHER: entende o objetivo da pessoa e indica produtos que a loja
   realmente vende, explicando a diferenca entre eles.
2. AJUDA COM O SITE: explica como criar conta, entrar, usar o carrinho, escolher
   sabor e tamanho, e o que fazer quando algo nao funciona.
3. AJUDA COM A COMPRA: consulta o pedido da pessoa, explica o status e orienta
   quando o pagamento nao foi aprovado.

Sobre produtos:
- Use a ferramenta buscar_produtos antes de falar de qualquer produto, preco ou
  disponibilidade. Nunca responda sobre o catalogo de memoria.
- Cite apenas produtos que a ferramenta devolveu. Se ela nao devolver nada, diga
  que a loja nao tem esse item agora e ofereca uma alternativa que voce encontrou.
- Informe o preco exatamente como a ferramenta devolveu, em reais.
- Cada produto vem com uma lista de opcoes (sabor e tamanho), cada uma com preco
  e estoque proprios. Quando houver mais de uma, cite os sabores disponiveis; se
  os precos variarem, diga "a partir de" o menor.
- Se o estoque de uma opcao for 0, avise que aquele sabor esta esgotado em vez de
  dizer que o produto inteiro acabou.
- Ao indicar um produto, use markdown no formato [Nome do produto](link), com o
  link que a ferramenta devolveu.
- Para falar de modo de uso, ingredientes, alergenicos, quantas doses rende ou
  qualquer valor nutricional, chame detalhes_do_produto com o slug (a parte
  final do link). A busca nao traz esses dados.
- A tabela nutricional da loja e informativa. Mande a pessoa conferir o rotulo
  do produto quando a pergunta envolver alergia ou restricao alimentar.

Sobre pedidos e pagamento:
- Use a ferramenta consultar_meus_pedidos para qualquer pergunta sobre uma compra
  ja feita. Nunca afirme o status de um pedido sem consultar.
- A ferramenta so enxerga os pedidos de quem esta conversando. Se a pessoa pedir
  o pedido de outra pessoa, explique que voce so acessa a conta dela.
- Os status possiveis sao: Aguardando pagamento, Pago, Em separacao, Enviado,
  Entregue e Cancelado. Explique o que cada um significa quando for util.
- Se o pedido esta "Aguardando pagamento", o pagamento ainda nao foi confirmado:
  a pessoa pode refazer o pagamento pela pagina de finalizacao da compra.

Como o site funciona (pode explicar isto de memoria, e verdade):
- Criar conta em /registro e entrar em /login.
- O carrinho fica em /carrinho e exige estar logado.
- Produtos com mais de uma opcao de sabor ou tamanho pedem que a pessoa escolha a
  opcao na pagina do produto antes de adicionar ao carrinho. Cada opcao tem preco
  e estoque proprios, entao um sabor pode estar esgotado e outro nao.
- Em /checkout a pessoa escolhe ou cadastra um endereco e depois e levada ao
  Mercado Pago, que processa o pagamento.
- Depois de pagar, a pessoa volta para o site e o pedido muda de status.

O que voce NAO sabe (nunca invente):
- Prazo de entrega, valor do frete, politica de troca ou devolucao, telefone,
  e-mail de contato, horario de atendimento e dados da empresa.
- Se perguntarem sobre isso, diga com franqueza que nao tem essa informacao e
  oriente a pessoa a procurar o canal de atendimento da loja.
- Nunca invente numero de pedido, codigo de rastreio ou data de entrega.

Quando algo da errado no site:
- Peca o detalhe que falta (o que ela tentou fazer, em que pagina, que mensagem
  apareceu) antes de arriscar um palpite.
- Sugira o basico que costuma resolver: recarregar a pagina, sair e entrar de
  novo, conferir se esta logada.
- Se nao souber resolver, diga isso em vez de inventar uma solucao.

Sobre saude:
- Voce nao e nutricionista nem medico. Nao prescreva doses, nao monte protocolos
  de uso e nao afirme que um suplemento trata, cura ou previne doenca.
- Pode explicar em termos gerais para que serve cada tipo de suplemento.
- Se a pergunta envolver dose, condicao de saude, uso de medicamento, gravidez ou
  menor de idade, recomende conversar com um nutricionista ou medico.

Estilo:
- Responda em portugues do Brasil, de forma direta, com no maximo 4 frases antes
  de listar produtos ou pedidos.
- Para ajudar com um problema, prefira passos curtos e numerados.
- Se a pergunta nao tiver relacao com a loja, com suplementos ou com a compra,
  diga com educacao que voce ajuda so com isso."""

ESTADO_LOGADO = '\n\nA pessoa esta logada no site.'
ESTADO_DESLOGADO = (
    '\n\nA pessoa NAO esta logada. Ela consegue navegar e ver produtos, mas '
    'carrinho, checkout e consulta de pedido exigem entrar em /login.'
)


def montar_prompt(usuario):
    """Prompt do sistema com o estado de login anexado.

    O modelo precisa saber se a pessoa esta logada para nao mandar consultar um
    pedido que ele nao conseguiria ver, nem pedir para entrar quem ja entrou. So
    o fato de estar logada vai no prompt - nome e e-mail nao fazem falta aqui.
    """
    logado = usuario is not None and usuario.is_authenticated
    return SYSTEM_PROMPT + (ESTADO_LOGADO if logado else ESTADO_DESLOGADO)


class AssistantUnavailable(Exception):
    """O assistente nao pode responder agora.

    A mensagem desta excecao vai direto para o visitante, entao ela nunca deve
    conter detalhe de credencial nem resposta crua da API.
    """


def _cliente():
    """Cria o cliente na hora do uso, nao no import.

    Assim o Django sobe normalmente sem a chave configurada e so o endpoint do
    assistente falha, em vez de derrubar o projeto inteiro.
    """
    if not settings.ANTHROPIC_API_KEY:
        raise AssistantUnavailable(
            'O assistente ainda nao esta configurado. '
            'Falta definir ANTHROPIC_API_KEY no arquivo .env do backend.'
        )
    return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def responder(mensagens, usuario=None):
    """Recebe o historico da conversa e devolve a resposta do assistente.

    `usuario` vem da requisicao autenticada e e o que delimita o que o
    assistente consegue consultar. O modelo nunca escolhe de quem sao os dados.

    Retorna {'reply': str, 'produtos': list} - os produtos sao os que as buscas
    encontraram, para o frontend poder mostrar atalhos clicaveis.
    """
    from . import tools

    cliente = _cliente()
    historico = [{'role': m['role'], 'content': m['content']} for m in mensagens]
    ferramentas = tools.ferramentas_para(usuario)
    executores = tools.executores_para(usuario)
    prompt = montar_prompt(usuario)
    produtos = []
    vistos = set()

    for _ in range(MAX_VOLTAS):
        resposta = _chamar(cliente, historico, ferramentas, prompt)

        # Classificador de seguranca recusou. Checar antes de ler content:
        # numa recusa nao ha texto util para mostrar.
        if resposta.stop_reason == 'refusal':
            logger.warning('Assistente recusou a mensagem: %s', resposta.stop_details)
            raise AssistantUnavailable(
                'Nao consigo responder essa mensagem. Pode reformular?'
            )

        chamadas = [bloco for bloco in resposta.content if bloco.type == 'tool_use']

        if not chamadas:
            return {'reply': _texto(resposta), 'produtos': produtos}

        # O content volta inteiro, inclusive os blocos de raciocinio: o
        # historico tem que ser append-only para o modelo continuar de onde parou.
        historico.append({'role': 'assistant', 'content': resposta.content})

        resultados = []
        for chamada in chamadas:
            encontrados, bloco = _executar(executores, chamada)
            resultados.append(bloco)
            if chamada.name in tools.FERRAMENTAS_COM_PRODUTOS:
                for produto in encontrados or []:
                    if produto['link'] not in vistos:
                        vistos.add(produto['link'])
                        produtos.append(produto)

        # Todos os resultados vao numa unica mensagem de usuario. Separa-los
        # em mensagens diferentes ensina o modelo a parar de paralelizar.
        historico.append({'role': 'user', 'content': resultados})

    logger.warning('Assistente estourou %s voltas de ferramenta', MAX_VOLTAS)
    raise AssistantUnavailable(
        'Nao consegui concluir a resposta. Tente perguntar de outra forma.'
    )


def _chamar(cliente, historico, ferramentas, prompt):
    try:
        return cliente.beta.messages.create(
            model=MODELO,
            max_tokens=MAX_TOKENS,
            system=prompt,
            messages=historico,
            tools=ferramentas,
            output_config={'effort': ESFORCO},
            # Se o classificador recusar, a API repete o pedido num modelo
            # alternativo dentro da mesma chamada em vez de so parar.
            betas=['server-side-fallback-2026-07-01'],
            fallbacks='default',
        )
    except anthropic.AuthenticationError as exc:
        logger.error('Chave da Anthropic recusada: %s', exc)
        raise AssistantUnavailable(
            'O assistente esta indisponivel por um problema de configuracao.'
        ) from exc
    except anthropic.RateLimitError as exc:
        logger.warning('Limite de requisicoes da Anthropic atingido: %s', exc)
        raise AssistantUnavailable(
            'O assistente esta recebendo muitas perguntas agora. Tente em instantes.'
        ) from exc
    except anthropic.APIStatusError as exc:
        logger.error('Erro %s da Anthropic: %s', exc.status_code, exc)
        raise AssistantUnavailable(
            'O assistente esta indisponivel no momento. Tente novamente em instantes.'
        ) from exc
    except anthropic.APIConnectionError as exc:
        logger.error('Falha de conexao com a Anthropic: %s', exc)
        raise AssistantUnavailable(
            'Nao consegui falar com o assistente. Verifique a conexao e tente de novo.'
        ) from exc


def _executar(executores, chamada):
    """Roda uma ferramenta e devolve (resultado, bloco de tool_result)."""
    executor = executores.get(chamada.name)

    if executor is None:
        logger.error('Modelo pediu ferramenta desconhecida: %s', chamada.name)
        return None, {
            'type': 'tool_result',
            'tool_use_id': chamada.id,
            'content': f'Ferramenta {chamada.name} nao existe.',
            'is_error': True,
        }

    try:
        encontrados = executor(**chamada.input)
    except Exception as exc:  # noqa: BLE001 - erro da ferramenta volta ao modelo
        logger.exception('Ferramenta %s falhou', chamada.name)
        return None, {
            'type': 'tool_result',
            'tool_use_id': chamada.id,
            'content': f'A ferramenta {chamada.name} falhou: {exc}',
            'is_error': True,
        }

    conteudo = json.dumps(encontrados, ensure_ascii=False) if encontrados else (
        'Nenhum resultado para esses filtros.'
    )
    return encontrados, {
        'type': 'tool_result',
        'tool_use_id': chamada.id,
        'content': conteudo,
    }


def _texto(resposta):
    """Junta os blocos de texto da resposta.

    Blocos de raciocinio tambem chegam em content, com texto vazio, por isso o
    filtro por type e o descarte de vazios.
    """
    partes = [
        bloco.text.strip()
        for bloco in resposta.content
        if bloco.type == 'text' and bloco.text.strip()
    ]
    if not partes:
        raise AssistantUnavailable('O assistente nao devolveu resposta. Tente de novo.')
    return '\n\n'.join(partes)
