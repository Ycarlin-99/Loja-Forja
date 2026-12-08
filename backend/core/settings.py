from pathlib import Path
from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'rest_framework',
    'rest_framework.authtoken',
    'django_filters',
    'corsheaders',

    'catalog',
    'orders',
    'payments',
    'assistant',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

# Motor do banco: 'mysql' (padrao, usado em producao) ou 'sqlite' (atalho para
# desenvolvimento local, quando nao ha um servidor MySQL disponivel na maquina).
# Controlado por DB_ENGINE no .env.
DB_ENGINE = config('DB_ENGINE', default='mysql')

if DB_ENGINE == 'sqlite':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': config('DB_NAME'),
            'USER': config('DB_USER'),
            'PASSWORD': config('DB_PASSWORD'),
            'HOST': config('DB_HOST', default='localhost'),
            'PORT': config('DB_PORT', default='3306'),
            'OPTIONS': {
                'charset': 'utf8mb4',
            },
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Sao_Paulo'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_FILTER_BACKENDS': ['django_filters.rest_framework.DjangoFilterBackend'],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_PAGINATION_CLASS': 'core.pagination.PaginacaoPadrao',
    'PAGE_SIZE': 12,
    # O endpoint do assistente e publico e cada pergunta custa tokens. Sem um
    # teto, uma aba presa num loop ou um robo consumiria a cota da loja.
    # O escopo 'assistant' e aplicado em assistant/views.py.
    'DEFAULT_THROTTLE_RATES': {
        'assistant': config('ASSISTANT_RATE_LIMIT', default='60/hour'),
    },
}

CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', default='http://localhost:5173', cast=Csv())

# Frete. Valores de exemplo: a loja ainda nao tem regra real nem integracao com
# transportadora. Defina no .env antes de usar para valer.
SHIPPING_FLAT_RATE = config('SHIPPING_FLAT_RATE', default='24.90')
SHIPPING_FREE_ABOVE = config('SHIPPING_FREE_ABOVE', default='299.00')

# Vitrine de preco: desconto a vista (Pix/boleto) e parcelamento sem juros.
# TAMBEM SAO VALORES DE EXEMPLO. O desconto sai da margem e o parcelamento sem
# juros e pago em taxa ao adquirente - ver backend/core/precos.py. Zerar
# PIX_DISCOUNT_PERCENT desliga o preco a vista; INSTALLMENTS_MAX menor que 2
# desliga o parcelamento. A loja continua funcionando nos dois casos.
PIX_DISCOUNT_PERCENT = config('PIX_DISCOUNT_PERCENT', default='10')
INSTALLMENTS_MAX = config('INSTALLMENTS_MAX', default='6', cast=int)
# Parcela minima: evita oferecer "6x de R$ 4,98", que ninguem anuncia.
INSTALLMENTS_MIN_VALUE = config('INSTALLMENTS_MIN_VALUE', default='20.00')

MERCADOPAGO_ACCESS_TOKEN = config('MERCADOPAGO_ACCESS_TOKEN', default='')
# Segredo da assinatura do webhook do Mercado Pago (painel -> Webhooks).
# Vazio desliga a validacao: melhor nao validar do que validar errado e
# descartar notificacao legitima de pagamento em silencio.
MERCADOPAGO_WEBHOOK_SECRET = config('MERCADOPAGO_WEBHOOK_SECRET', default='')
FRONTEND_URL = config('FRONTEND_URL', default='http://localhost:5173')
BACKEND_URL = config('BACKEND_URL', default='http://localhost:8000')

# Chave do assistente de IA. Fica so no servidor: se fosse para o frontend, o
# Vite a empacotaria em texto puro no bundle publico. Sem ela o site funciona
# normalmente e so o chat responde que nao esta configurado.
ANTHROPIC_API_KEY = config('ANTHROPIC_API_KEY', default='')
