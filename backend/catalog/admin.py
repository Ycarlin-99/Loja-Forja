"""Painel de gestão do catálogo.

O formulário de produto cresceu junto com a loja: hoje são quatro blocos
filhos (variações, destaques, tabela nutricional e imagens). Empilhados e
todos abertos, cadastrar um produto vira uma rolagem longa, então só as
variações nascem abertas — sem elas o produto não tem preço nem estoque e
não dá para vender. O resto abre em um clique.
"""
from django.contrib import admin, messages
from django.db import transaction
from django.db.models import Count, Sum
from django.utils.html import format_html

from .models import (
    ESTOQUE_BAIXO,
    Brand,
    Category,
    NutritionFact,
    Product,
    ProductHighlight,
    ProductImage,
    ProductQuestion,
    ProductVariant,
)


VERMELHO = '#c0392b'
LARANJA = '#d35400'


def _destaque(texto, cor):
    """Texto colorido para a lista do admin.

    Sempre por placeholder: o Django 6 recusa `format_html` sem argumentos,
    justamente para ninguém passar texto de fora já montado em HTML.
    """
    return format_html('<b style="color:{}">{}</b>', cor, texto)


def _foi_vendido(produto):
    """O produto tem item de pedido apontando para alguma variação dele?

    Importado aqui dentro para catalog não depender de orders no topo do
    módulo, como em views.py.
    """
    from orders.models import OrderItem

    return OrderItem.objects.filter(variant__product=produto).exists()


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ['flavor', 'weight_grams', 'price', 'promotional_price',
              'stock_quantity', 'is_active', 'position']
    verbose_name = 'variação'
    verbose_name_plural = 'Variações (preço e estoque moram aqui)'


class ProductHighlightInline(admin.TabularInline):
    model = ProductHighlight
    extra = 2
    fields = ['position', 'title', 'text']
    classes = ['collapse']
    verbose_name_plural = 'Destaques ("por que este produto")'


class NutritionFactInline(admin.TabularInline):
    model = NutritionFact
    extra = 3
    fields = ['position', 'name', 'amount', 'daily_value']
    classes = ['collapse']


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'variant', 'is_primary', 'order']
    classes = ['collapse']

    def get_formset(self, request, obj=None, **kwargs):
        # Guardado no request, e não em self: o admin reusa a instância do
        # inline entre requisições, e num servidor com threads um produto
        # veria o dropdown do outro.
        request._produto_do_formulario = obj
        return super().get_formset(request, obj, **kwargs)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limita o sabor da imagem às variações deste produto.

        Sem isto o campo lista as 70 variações da loja inteira, e escolher o
        sabor de uma foto vira caça num dropdown gigante — com o risco de
        pendurar a imagem no produto errado.
        """
        if db_field.name == 'variant':
            produto = getattr(request, '_produto_do_formulario', None)
            kwargs['queryset'] = (
                ProductVariant.objects.filter(product=produto)
                if produto
                else ProductVariant.objects.none()
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'produtos']
    prepopulated_fields = {'slug': ('name',)}
    # Exigido pelo autocomplete_fields do produto.
    search_fields = ['name']

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(total=Count('products'))

    @admin.display(description='Produtos', ordering='total')
    def produtos(self, obj):
        return obj.total


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'produtos']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(total=Count('products'))

    @admin.display(description='Produtos', ordering='total')
    def produtos(self, obj):
        return obj.total


class EstoqueFilter(admin.SimpleListFilter):
    """Filtro por situação de estoque — a pergunta que o lojista faz."""

    title = 'situação do estoque'
    parameter_name = 'estoque'

    def lookups(self, request, model_admin):
        return [
            ('acabando', f'Acabando (1 a {ESTOQUE_BAIXO})'),
            ('esgotado', 'Esgotado'),
            ('ok', 'Com estoque'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'acabando':
            return queryset.filter(
                total_estoque__gt=0, total_estoque__lte=ESTOQUE_BAIXO
            )
        if self.value() == 'esgotado':
            return queryset.filter(total_estoque=0)
        if self.value() == 'ok':
            return queryset.filter(total_estoque__gt=ESTOQUE_BAIXO)
        return queryset


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'miniatura', 'name', 'brand', 'category', 'faixa_de_preco',
        'variacoes', 'estoque', 'ja_vendido', 'is_active',
    ]
    list_display_links = ['miniatura', 'name']
    list_filter = ['is_active', EstoqueFilter, 'category', 'brand', 'product_type']
    search_fields = ['name', 'variants__flavor', 'brand__name']
    list_editable = ['is_active']
    list_per_page = 25
    prepopulated_fields = {'slug': ('name',)}
    autocomplete_fields = ['category', 'brand']
    # Botão "Salvar como novo" no rodapé do formulário: abre o produto
    # preenchido e salva como outro. Serve para cadastrar o irmão de um
    # produto que já existe sem redigitar nada.
    save_as = True
    save_on_top = True
    inlines = [
        ProductVariantInline, ProductHighlightInline,
        NutritionFactInline, ProductImageInline,
    ]
    actions = ['duplicar', 'ativar', 'desativar']

    fieldsets = [
        (None, {
            'fields': ['name', 'slug', 'category', 'brand', 'product_type',
                       'description', 'is_active'],
        }),
        ('Informações do rótulo', {
            'fields': ['serving_size', 'serving_grams', 'usage_instructions',
                       'ingredients', 'allergens', 'warnings',
                       'storage_instructions', 'age_group'],
            'classes': ['collapse'],
            'description': 'Viram abas na página do produto. Aba sem conteúdo '
                           'não aparece no site, então dá para preencher aos poucos.',
        }),
    ]

    def get_queryset(self, request):
        # As colunas abaixo leem as variações de cada linha: sem o prefetch, a
        # lista faria uma consulta por produto. O estoque vem somado no SQL.
        return (
            super().get_queryset(request)
            .select_related('category', 'brand')
            .prefetch_related('variants', 'images')
            .annotate(total_estoque=Sum('variants__stock_quantity'))
        )

    # ---------- colunas ----------

    @admin.display(description='')
    def miniatura(self, obj):
        imagem = obj.images.filter(is_primary=True).first() or obj.images.first()
        if not imagem:
            return '—'
        return format_html(
            '<img src="{}" style="height:40px;width:40px;object-fit:cover;'
            'border-radius:4px" alt="">',
            imagem.image.url,
        )

    @admin.display(description='Preço')
    def faixa_de_preco(self, obj):
        if obj.current_price is None:
            return '—'
        if obj.has_price_range:
            return f'R$ {obj.current_price:.2f} a R$ {obj.max_price:.2f}'
        return f'R$ {obj.current_price:.2f}'

    @admin.display(description='Variações')
    def variacoes(self, obj):
        return obj.variant_count

    @admin.display(description='Estoque', ordering='total_estoque')
    def estoque(self, obj):
        total = obj.total_estoque or 0
        if total == 0:
            return _destaque('esgotado', VERMELHO)
        if total <= ESTOQUE_BAIXO:
            return _destaque(f'{total} — acabando', LARANJA)
        return total

    @admin.display(boolean=True, description='Vendido')
    def ja_vendido(self, obj):
        """Marca o que não pode mais ser apagado, e por quê."""
        return _foi_vendido(obj)

    # ---------- ações ----------

    @admin.action(description='Duplicar (cria uma cópia desligada)')
    def duplicar(self, request, queryset):
        copiados = 0
        for produto in list(queryset):
            variacoes = list(produto.variants.all())
            destaques = list(produto.highlights.all())
            nutrientes = list(produto.nutrition_facts.all())

            with transaction.atomic():
                produto.pk = None
                produto._state.adding = True
                produto.name = f'{produto.name} (cópia)'
                produto.slug = ''  # _build_slug monta um novo, sem colidir
                # A cópia nasce desligada: ninguém quer um produto pela metade
                # aparecendo na vitrine enquanto ainda está sendo preenchido.
                produto.is_active = False
                produto.save()

                for v in variacoes:
                    v.pk = None
                    v._state.adding = True
                    v.product = produto
                    # Estoque não se copia: a cópia é outro produto e ainda
                    # não tem nenhuma unidade na prateleira.
                    v.stock_quantity = 0
                    v.save()

                for d in destaques:
                    d.pk, d._state.adding, d.product = None, True, produto
                    d.save()

                for n in nutrientes:
                    n.pk, n._state.adding, n.product = None, True, produto
                    n.save()

            copiados += 1

        self.message_user(
            request,
            f'{copiados} produto(s) duplicado(s). As cópias estão '
            f'DESATIVADAS, com estoque zerado e sem imagens — revise, '
            f'adicione as fotos e ative quando estiver pronto.',
            messages.SUCCESS,
        )

    @admin.action(description='Ativar (mostrar na loja)')
    def ativar(self, request, queryset):
        total = queryset.update(is_active=True)
        self.message_user(request, f'{total} produto(s) ativado(s).', messages.SUCCESS)

    @admin.action(description='Desativar (esconder da loja, sem apagar)')
    def desativar(self, request, queryset):
        total = queryset.update(is_active=False)
        self.message_user(
            request,
            f'{total} produto(s) desativado(s). Saíram da loja, mas continuam '
            f'aqui e no histórico de quem já comprou.',
            messages.SUCCESS,
        )

    # ---------- remoção ----------

    def has_delete_permission(self, request, obj=None):
        """Produto já vendido não se apaga.

        O banco também barra (`OrderItem.variant` é PROTECT), mas barrar só lá
        entrega uma tela de erro técnica depois de a pessoa já ter confirmado.
        Tirar o botão antes explica a regra no momento certo: o caminho para
        um produto que saiu de linha é desativar, não apagar — apagar
        reescreveria o pedido de quem comprou.
        """
        if obj is not None and _foi_vendido(obj):
            return False
        return super().has_delete_permission(request, obj)

    def delete_queryset(self, request, queryset):
        """Na remoção em massa, apaga o que pode e explica o que sobrou."""
        protegidos = [p for p in queryset if _foi_vendido(p)]
        livres = queryset.exclude(pk__in=[p.pk for p in protegidos])

        apagados = livres.count()
        livres.delete()

        if apagados:
            self.message_user(
                request, f'{apagados} produto(s) apagado(s).', messages.SUCCESS
            )
        if protegidos:
            nomes = ', '.join(p.name for p in protegidos[:5])
            resto = f' e mais {len(protegidos) - 5}' if len(protegidos) > 5 else ''
            self.message_user(
                request,
                f'Não apaguei {len(protegidos)} produto(s) porque já foram '
                f'vendidos: {nomes}{resto}. Apagar reescreveria o pedido de '
                f'quem comprou. Use a ação "Desativar" para tirá-los da loja.',
                messages.WARNING,
            )


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    """Tela de preço e estoque: dá para editar tudo direto na lista.

    É a tarefa mais repetida da loja — mudar preço e repor estoque —, e abrir
    um formulário por variação para trocar um número não se sustenta.
    """

    list_display = [
        'product', 'label', 'price', 'promotional_price',
        'stock_quantity', 'aviso_estoque', 'is_active',
    ]
    list_display_links = ['label']
    list_filter = ['is_active', 'product__category', 'product__brand']
    search_fields = ['product__name', 'flavor']
    list_editable = ['price', 'promotional_price', 'stock_quantity', 'is_active']
    list_per_page = 40
    autocomplete_fields = ['product']
    ordering = ['product__name', 'position']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product')

    @admin.display(description='Situação', ordering='stock_quantity')
    def aviso_estoque(self, obj):
        if obj.stock_quantity == 0:
            return _destaque('esgotado', VERMELHO)
        if obj.low_stock:
            return _destaque('acabando', LARANJA)
        return '—'


@admin.register(ProductQuestion)
class ProductQuestionAdmin(admin.ModelAdmin):
    """Caixa de entrada das perguntas. Abre nas pendentes, que é o trabalho."""

    list_display = ['product', 'autor', 'resumo', 'respondida', 'created_at']
    list_filter = ['answered_at', 'product__category']
    search_fields = ['question', 'answer', 'product__name', 'user__username']
    readonly_fields = ['product', 'user', 'question', 'created_at', 'answered_at']
    fields = ['product', 'user', 'question', 'created_at', 'answer', 'answered_at']
    ordering = ['answered_at', '-created_at']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product', 'user')

    @admin.display(description='Quem perguntou')
    def autor(self, obj):
        return obj.author_name

    @admin.display(description='Pergunta')
    def resumo(self, obj):
        texto = obj.question.strip()
        return texto if len(texto) <= 70 else f'{texto[:70]}…'

    @admin.display(boolean=True, description='Respondida')
    def respondida(self, obj):
        return obj.is_answered
