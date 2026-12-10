from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

# Por quantos dias um produto novo recebe o selo de lancamento. Prazo e nao
# campo manual: selo que alguem precisa ligar e desligar na mao fica aceso para
# sempre, e "lancamento" de dois anos nao informa nada.
DIAS_DE_LANCAMENTO = 45

# Abaixo disso o estoque vira aviso de "ultimas unidades" na vitrine.
ESTOQUE_BAIXO = 5


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Nome')
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, verbose_name='Descrição')

    class Meta:
        # Os nomes em português não são enfeite: são o que o painel mostra em
        # titulo de pagina, botao de adicionar e mensagem de confirmacao.
        verbose_name = 'categoria'
        verbose_name_plural = 'categorias'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Brand(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Nome')
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        verbose_name = 'marca'
        verbose_name_plural = 'marcas'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    """O produto como a pessoa pensa nele: "Whey Protein Concentrado".

    Preco, estoque, sabor e peso NAO ficam aqui: moram em ProductVariant. Um
    produto sem sabor tambem tem uma variacao, so que unica. Assim a loja trata
    "um sabor" e "cinco sabores" pelo mesmo caminho, e o carrinho sempre aponta
    para algo que tem preco e estoque proprios.
    """

    class ProductType(models.TextChoices):
        PROTEIN = 'protein', 'Proteína'
        CREATINE = 'creatine', 'Creatina'
        PRE_WORKOUT = 'pre_workout', 'Pré-treino'
        VITAMIN = 'vitamin', 'Vitamina/Mineral'
        AMINO_ACID = 'amino_acid', 'Aminoácido'
        CARBOHYDRATE = 'carbohydrate', 'Carboidrato'
        THERMOGENIC = 'thermogenic', 'Termogênico'
        BAR = 'bar', 'Barra e Snack'
        OTHER = 'other', 'Outro'

    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='products',
        verbose_name='Categoria',
    )
    brand = models.ForeignKey(
        Brand, on_delete=models.PROTECT, related_name='products',
        verbose_name='Marca',
    )
    name = models.CharField(max_length=200, verbose_name='Nome')
    slug = models.SlugField(
        max_length=220, unique=True, blank=True,
        help_text='Endereço do produto no site. Deixe em branco para gerar pelo nome.',
    )
    product_type = models.CharField(
        max_length=20, choices=ProductType.choices, default=ProductType.OTHER,
        verbose_name='Tipo',
    )
    description = models.TextField(blank=True, verbose_name='Descrição')

    # Informacoes de rotulo. Ficam no produto, e nao na variacao: sabores
    # diferentes do mesmo whey variam pouco, e lojas publicam uma tabela so.
    usage_instructions = models.TextField(
        blank=True, verbose_name='Modo de uso',
        help_text='Como tomar: quantidade, momento e forma de preparo.',
    )
    ingredients = models.TextField(
        blank=True, verbose_name='Ingredientes',
        help_text='Composicao, como aparece no rotulo.',
    )
    warnings = models.TextField(
        blank=True, verbose_name='Advertências',
        help_text='Alergenicos, contraindicacoes e avisos obrigatorios.',
    )
    serving_size = models.CharField(
        max_length=80, blank=True, verbose_name='Porção',
        help_text='Como a porcao aparece no rotulo. Ex.: 30 g (1 scoop).',
    )
    serving_grams = models.PositiveIntegerField(
        null=True, blank=True, verbose_name='Porção em gramas',
        help_text='Opcional. Preenchido, calcula quantas doses rendem em cada tamanho.',
    )
    # Separado de `warnings` de proposito: alergenico e a informacao que alguem
    # procura com pressa, e as vezes com risco real. Misturado num bloco de
    # advertencias gerais, vira a quarta linha de um paragrafo que ninguem le.
    allergens = models.CharField(
        max_length=240, blank=True, verbose_name='Alérgicos',
        help_text='Como vem no rótulo. Ex.: CONTÉM DERIVADOS DE LEITE E SOJA.',
    )
    storage_instructions = models.TextField(
        blank=True, verbose_name='Conservação',
        help_text='Como guardar e por quanto tempo usar depois de aberto.',
    )
    age_group = models.CharField(
        max_length=160, blank=True, verbose_name='Indicado para',
        help_text='Grupo populacional do rótulo. Ex.: maiores de 19 anos.',
    )

    is_active = models.BooleanField(
        default=True, verbose_name='Ativo',
        help_text='Desmarcado, o produto some da loja mas continua aqui e no '
                  'histórico de quem já comprou.',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Atualizado em')

    class Meta:
        verbose_name = 'produto'
        verbose_name_plural = 'produtos'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._build_slug()
        super().save(*args, **kwargs)

    def _build_slug(self):
        """Monta um slug unico.

        So o nome nao basta: duas marcas vendendo 'Creatina Monohidratada'
        gerariam o mesmo slug e o banco recusaria a segunda. Quando houver
        conflito a marca entra no slug; se ainda assim colidir, um numero
        no fim resolve.
        """
        base = slugify(self.name)
        candidatos = [base]
        if self.brand_id:
            candidatos.append(slugify(f'{base}-{self.brand.name}'))

        for candidato in candidatos:
            if not Product.objects.filter(slug=candidato).exists():
                return candidato

        raiz = candidatos[-1]
        numero = 2
        while Product.objects.filter(slug=f'{raiz}-{numero}').exists():
            numero += 1
        return f'{raiz}-{numero}'

    @property
    def active_variants(self):
        """Usa a lista ja carregada quando houver prefetch, evitando N+1."""
        return [v for v in self.variants.all() if v.is_active]

    @property
    def current_price(self):
        """Menor preco vigente entre as variacoes - o "a partir de" da vitrine."""
        precos = [v.current_price for v in self.active_variants]
        return min(precos) if precos else None

    @property
    def max_price(self):
        precos = [v.current_price for v in self.active_variants]
        return max(precos) if precos else None

    @property
    def has_price_range(self):
        """True quando as variacoes tem precos diferentes entre si."""
        return self.current_price is not None and self.current_price != self.max_price

    @property
    def in_stock(self):
        return any(v.stock_quantity > 0 for v in self.active_variants)

    @property
    def variant_count(self):
        return len(self.active_variants)

    @property
    def cheapest_variant(self):
        """A variacao que define o preco anunciado na vitrine."""
        ativas = self.active_variants
        return min(ativas, key=lambda v: v.current_price) if ativas else None

    @property
    def discount_percent(self):
        """Desconto da variacao anunciada, arredondado. None sem promocao.

        E o numero do selo "-18%". Sai daqui e nao da tela porque a tela
        receberia dois precos e teria que refazer a conta - e o card da vitrine
        nem recebe as variacoes.
        """
        variacao = self.cheapest_variant
        return variacao.discount_percent if variacao else None

    @property
    def is_new(self):
        return self.created_at is not None and (
            timezone.now() - self.created_at <= timedelta(days=DIAS_DE_LANCAMENTO)
        )

    @property
    def low_stock(self):
        """Pouca unidade na variacao anunciada, mas ainda da para comprar."""
        variacao = self.cheapest_variant
        return bool(variacao and variacao.low_stock)

    def __str__(self):
        return self.name


class ProductVariant(models.Model):
    """Uma opcao comprável de um produto: o sabor e o tamanho que vao ao carrinho."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='variants',
        verbose_name='Produto',
    )
    flavor = models.CharField(max_length=100, blank=True, verbose_name='Sabor')
    weight_grams = models.PositiveIntegerField(
        null=True, blank=True, verbose_name='Peso (g)',
        help_text='Peso líquido em gramas.',
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Preço')
    promotional_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        verbose_name='Preço promocional',
        help_text='Preenchido, vira o preço cobrado e o cheio aparece riscado.',
    )
    stock_quantity = models.PositiveIntegerField(default=0, verbose_name='Estoque')
    is_active = models.BooleanField(default=True, verbose_name='Ativa')
    position = models.PositiveSmallIntegerField(
        default=0, verbose_name='Ordem', help_text='Ordem de exibição.',
    )

    class Meta:
        verbose_name = 'variação'
        verbose_name_plural = 'variações'
        ordering = ['position', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'flavor', 'weight_grams'],
                name='variacao_unica_por_produto',
            )
        ]

    @property
    def current_price(self):
        return self.promotional_price if self.promotional_price else self.price

    @property
    def is_on_sale(self):
        return self.promotional_price is not None

    @property
    def in_stock(self):
        return self.stock_quantity > 0

    @property
    def low_stock(self):
        return 0 < self.stock_quantity <= ESTOQUE_BAIXO

    @property
    def discount_percent(self):
        """Quanto por cento a promocao tira do preco cheio. None sem promocao."""
        if not self.is_on_sale or self.price <= 0:
            return None
        queda = (self.price - self.current_price) / self.price * 100
        return int(round(queda))

    @property
    def price_per_serving(self):
        """Quanto custa cada dose. None quando nao da para calcular.

        E o numero que faz o pote de 1,8 kg parecer o que ele e: quase sempre
        mais caro no total e mais barato por dose. Sem isso, comparar tamanhos
        exige calculadora, e a pessoa leva o mais barato na etiqueta.
        """
        doses = self.servings
        if not doses:
            return None
        return (self.current_price / doses).quantize(Decimal('0.01'))

    @property
    def servings(self):
        """Quantas doses o tamanho rende, quando da para calcular.

        Depende do peso, que e da variacao, e da porcao, que e do produto -
        por isso o calculo mora aqui e nao no Product: 900 g e 1,8 kg do mesmo
        whey rendem numeros diferentes.
        """
        porcao = self.product.serving_grams
        if not porcao or not self.weight_grams:
            return None
        return self.weight_grams // porcao

    @property
    def label(self):
        """Como a variacao aparece no seletor e no carrinho."""
        partes = [self.flavor] if self.flavor else []
        if self.weight_grams:
            partes.append(f'{self.weight_grams}g')
        return ' · '.join(partes) if partes else 'Padrão'

    def __str__(self):
        return f'{self.product.name} ({self.label})'


class Review(models.Model):
    """Avaliação de um produto por um cliente.

    Aponta para o usuário, e não para Customer, de propósito: Customer mora em
    orders, que já importa catalog. A volta criaria importação circular.
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews'
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='Nota',
    )
    title = models.CharField(max_length=120, blank=True, verbose_name='Título')
    comment = models.TextField(verbose_name='Comentário')
    # Gravado na criação, não calculado na leitura: se a pessoa cancelar o
    # pedido depois, a avaliação continua sendo de quem comprou de fato.
    verified_purchase = models.BooleanField(
        default=False, verbose_name='Compra verificada'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'avaliação'
        verbose_name_plural = 'avaliações'
        constraints = [
            # Uma avaliação por pessoa por produto: sem isso, dá para inflar a
            # nota de um produto repetindo o envio.
            models.UniqueConstraint(
                fields=['product', 'user'], name='avaliacao_unica_por_pessoa'
            )
        ]

    @property
    def author_name(self):
        """Primeiro nome, ou o usuário. Sobrenome e e-mail não vão para a tela."""
        return self.user.first_name or self.user.get_username()

    def __str__(self):
        return f'{self.rating}/5 em {self.product.name}'


class NutritionFact(models.Model):
    """Uma linha da tabela nutricional.

    `amount` e `daily_value` sao texto, nao numero, porque a unidade muda de
    linha para linha ("24 g", "120 mg", "350 kcal") e o rotulo usa marcacoes
    que numero nenhum representa, como "**" para valor diario nao estabelecido.
    A tabela existe para ser lida, nao para ser somada.
    """

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='nutrition_facts'
    )
    name = models.CharField(max_length=80, verbose_name='Nutriente')
    amount = models.CharField(
        max_length=40, verbose_name='Quantidade por porção',
        help_text='Com a unidade. Ex.: 24 g, 120 mg, 350 kcal.',
    )
    daily_value = models.CharField(
        max_length=20, blank=True, verbose_name='%VD',
        help_text='Percentual do valor diário. Use ** quando não estabelecido.',
    )
    position = models.PositiveSmallIntegerField(default=0, verbose_name='Ordem')

    class Meta:
        ordering = ['position', 'id']
        verbose_name = 'informação nutricional'
        verbose_name_plural = 'tabela nutricional'
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'name'], name='nutriente_unico_por_produto'
            )
        ]

    def __str__(self):
        return f'{self.name}: {self.amount}'


class ProductHighlight(models.Model):
    """Um bloco de "por que este produto": titulo curto e uma frase.

    Existe separado da descricao porque cumpre outro papel. A descricao e um
    texto corrido que a pessoa le se já se interessou; os destaques sao o que
    ela varre em tres segundos para decidir se vale ler. Em campo de texto
    unico isso viraria uma lista com marcador, sem hierarquia nenhuma.

    Titulo e texto tem limite curto de proposito: destaque que virou paragrafo
    deixou de ser destaque.
    """

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='highlights'
    )
    title = models.CharField(
        max_length=80, verbose_name='Título',
        help_text='Curto e concreto. Ex.: 24 g de proteína por porção.',
    )
    text = models.CharField(
        max_length=240, verbose_name='Texto',
        help_text='Uma frase explicando o título.',
    )
    position = models.PositiveSmallIntegerField(default=0, verbose_name='Ordem')

    class Meta:
        ordering = ['position', 'id']
        verbose_name = 'destaque'
        verbose_name_plural = 'destaques'
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'title'], name='destaque_unico_por_produto'
            )
        ]

    def __str__(self):
        return self.title


class ProductQuestion(models.Model):
    """Pergunta de quem está pensando em comprar, respondida pela loja.

    Diferente de avaliação: avaliação é de quem já comprou e fala do passado;
    pergunta é de quem ainda não comprou e trava justo na dúvida que a página
    não respondeu. As duas na mesma lista se atrapalham.

    Só aparece no site depois de respondida. Pergunta pendurada sem resposta na
    página do produto não é transparência: é dúvida plantada na vitrine, e
    quem lê vai embora com ela.
    """

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='questions'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='product_questions',
    )
    question = models.TextField(verbose_name='Pergunta')
    answer = models.TextField(
        blank=True, verbose_name='Resposta da loja',
        help_text='Enquanto estiver vazia, a pergunta não aparece no site.',
    )
    answered_at = models.DateTimeField(null=True, blank=True, verbose_name='Respondida em')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'pergunta'
        verbose_name_plural = 'perguntas'

    def save(self, *args, **kwargs):
        # A data da resposta acompanha a resposta sozinha. Deixar os dois
        # campos soltos no admin garante o dia em que alguem preenche um e
        # esquece o outro - e a tela mostra "respondida em" sem resposta.
        tem_resposta = bool((self.answer or '').strip())
        if tem_resposta and not self.answered_at:
            self.answered_at = timezone.now()
        elif not tem_resposta:
            self.answered_at = None
        super().save(*args, **kwargs)

    @property
    def is_answered(self):
        return bool((self.answer or '').strip())

    @property
    def author_name(self):
        """Primeiro nome, como nas avaliações. Sobrenome e e-mail não saem."""
        return self.user.first_name or self.user.get_username()

    def __str__(self):
        return f'Pergunta em {self.product.name}'


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='images',
        verbose_name='Produto',
    )
    # Preenchido quando a imagem e daquele sabor especifico: assim trocar de
    # sabor no seletor troca a foto. Nulo = imagem que serve ao produto inteiro.
    variant = models.ForeignKey(
        ProductVariant, on_delete=models.CASCADE, related_name='images',
        null=True, blank=True, verbose_name='Variação',
        help_text='Deixe vazio para uma foto do produto inteiro.',
    )
    image = models.ImageField(upload_to='products/', verbose_name='Arquivo')
    is_primary = models.BooleanField(default=False, verbose_name='Principal')
    order = models.PositiveSmallIntegerField(default=0, verbose_name='Ordem')

    class Meta:
        verbose_name = 'imagem'
        verbose_name_plural = 'imagens'
        ordering = ['order']

    def __str__(self):
        return f'Imagem de {self.product.name}'
