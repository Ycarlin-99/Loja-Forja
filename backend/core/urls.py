from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from catalog.views import FlavorListView

from .api import api_root, router

admin.site.site_header = 'Loja Forja - Administração'
admin.site.site_title = 'Loja Forja'
admin.site.index_title = 'Painel de gestão'

urlpatterns = [
    path('admin/', admin.site.urls),

    # O índice vem antes do roteador para responder em /api/.
    path('api/', api_root, name='api-root'),
    path('api/flavors/', FlavorListView.as_view(), name='flavor-list'),
    path('api/', include(router.urls)),

    # Rotas que não são ViewSet: autenticação e carrinho.
    path('api/', include('orders.urls')),
    path('api/payments/', include('payments.urls')),
    path('api/assistant/', include('assistant.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
