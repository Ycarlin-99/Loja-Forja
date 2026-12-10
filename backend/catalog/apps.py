from django.apps import AppConfig


class CatalogConfig(AppConfig):
    name = 'catalog'
    # Sem isto o painel mostra a secao como "CATALOG", em caixa alta e em
    # ingles, porque o Django cai no nome do modulo quando nao ha rotulo.
    verbose_name = 'Catálogo'
