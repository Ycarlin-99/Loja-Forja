from django.core.management.base import BaseCommand

from catalog.models import Brand, Category, Product


class Command(BaseCommand):
    help = 'Popula o banco com categorias, marcas e produtos de exemplo para desenvolvimento.'

    def handle(self, *args, **options):
        categories = {
            'Proteínas': 'Whey, caseína e proteínas vegetais.',
            'Creatinas': 'Creatina monohidratada e formulações avançadas.',
            'Pré-treino': 'Suplementos para energia e foco antes do treino.',
            'Vitaminas e Minerais': 'Multivitamínicos e minerais essenciais.',
        }
        category_objs = {}
        for name, description in categories.items():
            category, _ = Category.objects.get_or_create(name=name, defaults={'description': description})
            category_objs[name] = category

        brands = ['Growth', 'Max Titanium', 'Integralmédica', 'Black Skull']
        brand_objs = {}
        for name in brands:
            brand, _ = Brand.objects.get_or_create(name=name)
            brand_objs[name] = brand

        products = [
            {
                'name': 'Whey Protein Concentrado', 'category': 'Proteínas', 'brand': 'Growth',
                'product_type': Product.ProductType.PROTEIN, 'flavor': 'Chocolate',
                'weight_grams': 900, 'price': 129.90, 'stock_quantity': 50,
                'description': 'Whey protein concentrado com 24g de proteína por dose.',
            },
            {
                'name': 'Whey Protein Isolado', 'category': 'Proteínas', 'brand': 'Max Titanium',
                'product_type': Product.ProductType.PROTEIN, 'flavor': 'Morango',
                'weight_grams': 900, 'price': 159.90, 'stock_quantity': 30,
                'description': 'Whey protein isolado de rápida absorção.',
            },
            {
                'name': 'Creatina Monohidratada', 'category': 'Creatinas', 'brand': 'Growth',
                'product_type': Product.ProductType.CREATINE, 'flavor': '',
                'weight_grams': 300, 'price': 79.90, 'stock_quantity': 100,
                'description': 'Creatina pura monohidratada, 100% pura.',
            },
            {
                'name': 'Pré-treino Explosion', 'category': 'Pré-treino', 'brand': 'Black Skull',
                'product_type': Product.ProductType.PRE_WORKOUT, 'flavor': 'Tangerina',
                'weight_grams': 150, 'price': 89.90, 'stock_quantity': 40,
                'description': 'Pré-treino com cafeína e beta-alanina para mais energia e foco.',
            },
            {
                'name': 'Multivitamínico Daily', 'category': 'Vitaminas e Minerais', 'brand': 'Integralmédica',
                'product_type': Product.ProductType.VITAMIN, 'flavor': '',
                'weight_grams': None, 'price': 49.90, 'stock_quantity': 60,
                'description': 'Complexo vitamínico completo para uso diário.',
            },
        ]

        created_count = 0
        for data in products:
            category = category_objs[data.pop('category')]
            brand = brand_objs[data.pop('brand')]
            _, created = Product.objects.get_or_create(
                name=data['name'], brand=brand,
                defaults={**data, 'category': category, 'brand': brand},
            )
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Seed concluído: {len(category_objs)} categorias, {len(brand_objs)} marcas, '
            f'{created_count} produtos criados.'
        ))
