"""Gera imagens ilustrativas para os produtos de exemplo.

As imagens sao desenhadas com Pillow (nao sao fotos reais): um pote ou frasco
estilizado, com a cor puxando para o sabor do produto. Servem para visualizar a
loja povoada durante o desenvolvimento, ja que `backend/media/` nao vai para o Git.

Uso:
    python manage.py seed_product_images
    python manage.py seed_product_images --force   # refaz quem ja tem imagem
"""

import unicodedata
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from catalog.models import Product, ProductImage, ProductVariant

CANVAS = 900

# Formato do recipiente por tipo de produto.
SHAPE_BY_TYPE = {
    Product.ProductType.PROTEIN: 'pote',
    Product.ProductType.CREATINE: 'pote',
    Product.ProductType.PRE_WORKOUT: 'pote',
    Product.ProductType.CARBOHYDRATE: 'pote',
    Product.ProductType.VITAMIN: 'frasco',
    Product.ProductType.AMINO_ACID: 'frasco',
    Product.ProductType.THERMOGENIC: 'frasco',
    # Barra desenhada como pote e so aproximacao: a geometria do rotulo assume
    # um recipiente alto. Trocar por um formato proprio exige refazer o layout.
    Product.ProductType.BAR: 'pote',
}

# Cor de destaque por tipo, usada quando o sabor nao sugere nada.
ACCENT_BY_TYPE = {
    Product.ProductType.PROTEIN: (255, 138, 76),
    Product.ProductType.CREATINE: (94, 200, 232),
    Product.ProductType.PRE_WORKOUT: (255, 110, 64),
    Product.ProductType.VITAMIN: (127, 227, 155),
    Product.ProductType.AMINO_ACID: (170, 150, 255),
    Product.ProductType.CARBOHYDRATE: (240, 196, 108),
    Product.ProductType.THERMOGENIC: (242, 92, 84),
    Product.ProductType.BAR: (196, 142, 96),
    Product.ProductType.OTHER: (200, 200, 210),
}

# O sabor manda na cor quando existir.
ACCENT_BY_FLAVOR = {
    'chocolate': (186, 118, 64),
    'cacau': (150, 95, 60),
    'morango': (236, 78, 110),
    'frutas vermelhas': (214, 62, 92),
    'baunilha': (233, 198, 130),
    'tangerina': (255, 146, 48),
    'laranja': (255, 146, 48),
    'limao': (190, 226, 92),
    'uva': (168, 120, 232),
    'coco': (226, 226, 232),
    'natural': (206, 208, 218),
}


def _sem_acento(texto):
    """Remove acentos para 'Limão' casar com a chave 'limao' da tabela acima."""
    return ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    )


def _font(size, bold=False):
    """Fonte do sistema, com alternativas para nao quebrar fora do Windows."""
    candidates = (
        ['C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf', 'DejaVuSans-Bold.ttf']
        if bold
        else ['C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf', 'DejaVuSans.ttf']
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _accent(variant):
    """A cor segue o sabor da variacao; sem sabor, segue o tipo do produto."""
    flavor = _sem_acento((variant.flavor or '').strip().lower())
    for key, color in ACCENT_BY_FLAVOR.items():
        if key in flavor:
            return color
    tipo = variant.product.product_type
    return ACCENT_BY_TYPE.get(tipo, ACCENT_BY_TYPE[Product.ProductType.OTHER])


def _mix(color_a, color_b, amount):
    """Interpola duas cores: amount=0 devolve a primeira, 1 devolve a segunda."""
    return tuple(round(a + (b - a) * amount) for a, b in zip(color_a, color_b))


def _title_lines(name, max_lines=2):
    """Quebra o nome em ate duas linhas equilibradas, em caixa alta."""
    words = name.upper().split()
    if len(words) <= 1:
        return words or ['']
    best, best_score = None, None
    for cut in range(1, len(words)):
        first, second = ' '.join(words[:cut]), ' '.join(words[cut:])
        score = abs(len(first) - len(second))
        if best_score is None or score < best_score:
            best, best_score = [first, second], score
    return best[:max_lines]


def _fit_font(draw, lines, max_width, start_size, bold=True):
    """Diminui a fonte ate o bloco de texto caber na largura disponivel."""
    size = start_size
    while size > 12:
        font = _font(size, bold=bold)
        widest = max(draw.textlength(line, font=font) for line in lines)
        if widest <= max_width:
            return font
        size -= 2
    return _font(12, bold=bold)


def _background(accent):
    """Fundo escuro com um brilho suave na cor do produto."""
    bg = Image.new('RGB', (CANVAS, CANVAS))
    draw = ImageDraw.Draw(bg)
    top, bottom = (26, 28, 34), (12, 13, 16)
    for y in range(CANVAS):
        draw.line([(0, y), (CANVAS, y)], fill=_mix(top, bottom, y / (CANVAS - 1)))

    glow = Image.new('RGBA', (CANVAS, CANVAS), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([170, 230, 730, 790], fill=accent + (64,))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    return Image.alpha_composite(bg.convert('RGBA'), glow)


def _shadow(base):
    """Sombra elitica sob o recipiente, para ele nao flutuar."""
    shadow = Image.new('RGBA', (CANVAS, CANVAS), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([270, 700, 630, 790], fill=(0, 0, 0, 150))
    return Image.alpha_composite(base, shadow.filter(ImageFilter.GaussianBlur(32)))


def _draw_container(draw, shape, accent):
    """Desenha o pote ou frasco e devolve a area util do rotulo."""
    dark = _mix(accent, (18, 19, 24), 0.62)
    mid = _mix(accent, (38, 40, 48), 0.38)
    light = _mix(accent, (255, 255, 255), 0.30)

    if shape == 'frasco':
        draw.rounded_rectangle([366, 168, 534, 250], radius=16, fill=light)
        draw.rounded_rectangle([386, 240, 514, 300], radius=8, fill=_mix(mid, (0, 0, 0), 0.2))
        body = [286, 288, 614, 742]
        radius = 42
    else:
        draw.rounded_rectangle([248, 206, 652, 292], radius=28, fill=light)
        body = [230, 276, 670, 742]
        radius = 48

    draw.rounded_rectangle(body, radius=radius, fill=mid)
    # Faixa de luz na lateral esquerda, dando volume ao recipiente.
    draw.rounded_rectangle(
        [body[0] + 22, body[1] + 36, body[0] + 70, body[3] - 44],
        radius=24,
        fill=_mix(mid, (255, 255, 255), 0.12),
    )
    draw.rounded_rectangle(body, radius=radius, outline=dark, width=5)

    label_top = body[1] + 108
    label = [body[0] + 26, label_top, body[2] - 26, label_top + 268]
    draw.rounded_rectangle(label, radius=22, fill=(246, 246, 249))
    draw.rounded_rectangle([label[0], label[1], label[2], label[1] + 74], radius=22, fill=accent)
    draw.rectangle([label[0], label[1] + 52, label[2], label[1] + 74], fill=accent)
    return label


def render_variant_image(variant):
    """Monta a ilustracao de uma variacao e devolve a imagem Pillow.

    E por variacao, nao por produto: cada sabor ganha a sua cor, entao trocar
    de sabor no seletor da loja troca a foto junto.
    """
    product = variant.product
    accent = _accent(variant)
    shape = SHAPE_BY_TYPE.get(product.product_type, 'pote')

    base = _shadow(_background(accent))
    overlay = Image.new('RGBA', (CANVAS, CANVAS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    label = _draw_container(draw, shape, accent)

    center_x = (label[0] + label[2]) / 2
    inner_width = (label[2] - label[0]) - 48

    brand_text = product.brand.name.upper()
    brand_font = _fit_font(draw, [brand_text], inner_width, 30, bold=True)
    draw.text((center_x, label[1] + 37), brand_text,
              font=brand_font, fill=(255, 255, 255), anchor='mm')

    lines = _title_lines(product.name)
    title_font = _fit_font(draw, lines, inner_width, 52)
    line_height = title_font.size + 10
    start_y = label[1] + 128 - (len(lines) - 1) * line_height / 2
    for index, line in enumerate(lines):
        draw.text((center_x, start_y + index * line_height), line,
                  font=title_font, fill=(26, 27, 33), anchor='mm')

    footer = variant.flavor.upper() if variant.flavor else product.get_product_type_display().upper()
    footer_font = _fit_font(draw, [footer], inner_width, 28, bold=False)
    # Sem peso declarado, o rodape desce para nao deixar um vao no rotulo.
    footer_y = label[3] - (54 if variant.weight_grams else 38)
    draw.text((center_x, footer_y), footer,
              font=footer_font, fill=_mix(accent, (40, 40, 48), 0.45), anchor='mm')

    if variant.weight_grams:
        draw.text((center_x, label[3] - 20), f'{variant.weight_grams}g',
                  font=_font(22, bold=True), fill=(120, 122, 134), anchor='mm')

    return Image.alpha_composite(base, overlay).convert('RGB')


def _nome_do_arquivo(variant):
    """Slug do produto + sabor + peso, para um arquivo por variacao."""
    partes = [variant.product.slug]
    if variant.flavor:
        partes.append(slugify(variant.flavor))
    if variant.weight_grams:
        partes.append(f'{variant.weight_grams}g')
    return '-'.join(partes) + '.png'


class Command(BaseCommand):
    help = 'Gera imagens ilustrativas (PNG) para as variações que ainda não têm imagem.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Regera a imagem tambem para variacoes que ja possuem uma.',
        )

    def handle(self, *args, **options):
        force = options['force']
        criadas, ignoradas = 0, 0

        variacoes = ProductVariant.objects.select_related('product__brand').all()

        for variacao in variacoes:
            if variacao.images.exists():
                if not force:
                    ignoradas += 1
                    continue
                # Apagar a linha nao apaga o arquivo: sem isto o disco acumula
                # orfaos e o Django passa a salvar com sufixo aleatorio no nome.
                for antiga in variacao.images.all():
                    antiga.image.delete(save=False)
                    antiga.delete()

            buffer = BytesIO()
            render_variant_image(variacao).save(buffer, format='PNG', optimize=True)

            # A primeira variacao do produto vira a imagem principal: e ela que
            # o card da vitrine mostra quando nenhum sabor foi escolhido ainda.
            primeira = not ProductImage.objects.filter(product=variacao.product).exists()
            imagem = ProductImage(
                product=variacao.product,
                variant=variacao,
                is_primary=primeira,
                order=variacao.position,
            )
            imagem.image.save(
                _nome_do_arquivo(variacao), ContentFile(buffer.getvalue()), save=True
            )
            criadas += 1
            self.stdout.write(f'  imagem gerada: {variacao}')

        mensagem = f'Imagens geradas: {criadas}.'
        if ignoradas:
            mensagem += f' Ignoradas (já tinham imagem): {ignoradas}. Use --force para refazer.'
        self.stdout.write(self.style.SUCCESS(mensagem))
