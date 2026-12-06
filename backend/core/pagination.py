from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class PaginacaoPadrao(PageNumberPagination):
    """Paginação que diz quantas páginas existem.

    O PageNumberPagination do DRF devolve só count/next/previous, o que basta
    para botões de "anterior" e "próxima". Para numerar as páginas o frontend
    precisaria dividir count pelo tamanho da página — e esse tamanho é decidido
    aqui no servidor. Em vez de o frontend chutar, o número vai na resposta.
    """

    page_size_query_param = 'page_size'
    max_page_size = 60

    def get_paginated_response(self, data):
        return Response({
            'count': self.page.paginator.count,
            'total_pages': self.page.paginator.num_pages,
            'current_page': self.page.number,
            'page_size': self.get_page_size(self.request),
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data,
        })
