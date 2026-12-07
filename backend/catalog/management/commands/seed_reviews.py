"""Cria avaliações de exemplo para a loja não abrir vazia de opinião.

ATENÇÃO — SÃO AVALIAÇÕES INVENTADAS.

Os comentários foram escritos para demonstração e os autores são usuários de
teste (`*.demo`). Não são opiniões de clientes reais sobre os produtos das
marcas do catálogo.

Antes de usar a loja para valer, apague tudo:

    python manage.py seed_reviews --limpar

Publicar avaliação falsa não é só dado de teste fora do lugar: é propaganda
enganosa, e no Brasil responde pelo Código de Defesa do Consumidor.

Uso:
    python manage.py seed_reviews
    python manage.py seed_reviews --limpar
"""
import random

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from catalog.models import Product, Review

AUTORES = [
    ('ana.demo', 'Ana'),
    ('bruno.demo', 'Bruno'),
    ('clara.demo', 'Clara'),
    ('diego.demo', 'Diego'),
    ('elisa.demo', 'Elisa'),
]

# Comentários genéricos o bastante para servir a qualquer suplemento, sem
# afirmar efeito, resultado ou propriedade de nenhum produto específico.
COMENTARIOS = [
    (5, 'Chegou rápido', 'Pedido entregue antes do prazo e bem embalado. Produto lacrado, como esperado.'),
    (4, 'Bom custo-benefício', 'Pelo preço, entrega o que promete. Já comprei outras vezes e sempre veio certo.'),
    (5, '', 'Segunda vez que compro aqui. Embalagem íntegra e rendimento como descrito no rótulo.'),
    (4, '', 'Atendeu o que eu esperava. O pote é menor do que parece na foto, mas rende bem.'),
    (3, 'Esperava mais do sabor', 'O produto em si é bom, mas o sabor não me agradou tanto. Questão de gosto.'),
    (5, 'Recomendo', 'Sem reclamações. Compra tranquila e o produto corresponde à descrição.'),
]


class Command(BaseCommand):
    help = 'Cria avaliações de exemplo (inventadas) nos produtos.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limpar', action='store_true',
            help='Apaga as avaliações de exemplo e os usuários .demo.',
        )
        parser.add_argument(
            '--produtos', type=int, default=15,
            help='Quantos produtos recebem avaliação (padrão: 15).',
        )

    def handle(self, *args, **options):
        if options['limpar']:
            demos = User.objects.filter(username__endswith='.demo')
            apagadas = Review.objects.filter(user__in=demos).delete()[0]
            contas = demos.delete()[0]
            self.stdout.write(self.style.SUCCESS(
                f'Removidas {apagadas} avaliações e {contas} contas de exemplo.'
            ))
            return

        autores = []
        for username, nome in AUTORES:
            user, _ = User.objects.get_or_create(
                username=username, defaults={'first_name': nome}
            )
            autores.append(user)

        # Semente fixa: rodar duas vezes dá o mesmo resultado, em vez de um
        # catálogo com notas diferentes a cada execução.
        sorteio = random.Random(42)
        produtos = list(Product.objects.filter(is_active=True)[:options['produtos']])
        criadas = 0

        for produto in produtos:
            quantos = sorteio.randint(1, 3)
            for user in sorteio.sample(autores, quantos):
                nota, titulo, comentario = sorteio.choice(COMENTARIOS)
                _, nova = Review.objects.get_or_create(
                    product=produto, user=user,
                    defaults={
                        'rating': nota, 'title': titulo, 'comment': comentario,
                        'verified_purchase': sorteio.random() < 0.6,
                    },
                )
                if nova:
                    criadas += 1

        self.stdout.write(self.style.SUCCESS(
            f'Avaliações criadas: {criadas}, em {len(produtos)} produtos.'
        ))
        self.stdout.write(self.style.WARNING(
            'Lembrete: são avaliações INVENTADAS, de usuários de teste. '
            'Apague com --limpar antes de usar a loja para valer.'
        ))
