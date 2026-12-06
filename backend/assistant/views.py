from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import services

PAPEIS_VALIDOS = {'user', 'assistant'}
# O endpoint e publico e cada chamada custa tokens. Estes limites existem para
# que uma aba aberta num loop, ou um robo, nao consuma a cota da loja.
MAX_MENSAGENS = 20
MAX_CARACTERES_MENSAGEM = 2000


def _validar(mensagens):
    """Devolve (mensagens, erro). Erro e None quando esta tudo certo."""
    if not isinstance(mensagens, list) or not mensagens:
        return None, 'Envie uma lista "messages" com ao menos uma mensagem.'

    if len(mensagens) > MAX_MENSAGENS:
        return None, f'A conversa passou de {MAX_MENSAGENS} mensagens. Recomece o chat.'

    limpas = []
    for mensagem in mensagens:
        if not isinstance(mensagem, dict):
            return None, 'Cada item de "messages" deve ser um objeto.'

        papel = mensagem.get('role')
        conteudo = mensagem.get('content')

        if papel not in PAPEIS_VALIDOS:
            return None, 'Cada mensagem precisa de "role" igual a "user" ou "assistant".'
        if not isinstance(conteudo, str) or not conteudo.strip():
            return None, 'Cada mensagem precisa de "content" em texto, nao vazio.'
        if len(conteudo) > MAX_CARACTERES_MENSAGEM:
            return None, f'Mensagem longa demais (limite de {MAX_CARACTERES_MENSAGEM} caracteres).'

        limpas.append({'role': papel, 'content': conteudo.strip()})

    if limpas[-1]['role'] != 'user':
        return None, 'A ultima mensagem precisa ser da pessoa (role "user").'

    return limpas, None


class ChatView(APIView):
    """POST /api/assistant/chat/ - uma rodada de conversa com o assistente.

    A conversa e sem estado no servidor: o frontend manda o historico inteiro a
    cada pergunta. Nada e gravado no banco.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'assistant'

    def post(self, request):
        mensagens, erro = _validar(request.data.get('messages'))
        if erro:
            return Response({'detail': erro}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # O usuario da requisicao delimita o que o assistente pode
            # consultar. Anonimo continua funcionando: so nao ve pedidos.
            resultado = services.responder(mensagens, usuario=request.user)
        except services.AssistantUnavailable as exc:
            return Response(
                {'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response(resultado)
