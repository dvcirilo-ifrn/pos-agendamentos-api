import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")

DEBUG = os.getenv("DEBUG", "False") == "True"

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

CSRF_TRUSTED_ORIGINS = [
    origem for origem in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if origem
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


if DEBUG:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME"),
            "USER": os.getenv("DB_USER"),
            "PASSWORD": os.getenv("DB_PASSWORD"),
            "HOST": os.getenv("DB_HOST"),
            "PORT": os.getenv("DB_PORT"),
        }
    }

    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": os.getenv("REDIS_URL"),
        }
    }


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


LANGUAGE_CODE = "pt-br"

TIME_ZONE = "America/Recife"

USE_I18N = True

USE_TZ = True


STATIC_URL = "static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"

MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "api.User"


CORS_ALLOW_ALL_ORIGINS = os.getenv("CORS_ALLOW_ALL_ORIGINS", "False") == "True"

CORS_ALLOWED_ORIGINS = [
    origem for origem in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if origem
]


if os.getenv("EMAIL_HOST"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

EMAIL_HOST = os.getenv("EMAIL_HOST", "")

EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))

EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True") == "True"

EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")

EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")

DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "webmaster@localhost")

PASSWORD_RESET_TIMEOUT = 60 * 60


REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": os.getenv("THROTTLE_ANON", "60/min"),
        "user": os.getenv("THROTTLE_USER", "300/min"),
        "auth": os.getenv("THROTTLE_AUTH", "10/min"),
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

HORARIOS_INTERVALO_MIN = 15

SPECTACULAR_SETTINGS = {
    "TITLE": "API de Agendamentos",
    "VERSION": "1.0.0",
    "DESCRIPTION": """
API genérica de agendamentos com várias organizações (multi-tenant).
Cada equipe usa a sua organização para construir um app diferente
(barbearia, clínica veterinária, academia, oficina...).

## Como usar

1. **Cadastro**: `POST /api/auth/cadastro/` informando o `slug` da organização.
   O usuário é criado no grupo **Cliente** daquela organização.
2. **Login**: `POST /api/auth/login/` com `organizacao`, `email` e `senha`.
   A resposta traz dois tokens: `access` e `refresh`.
3. **Requisições autenticadas**: envie o cabeçalho
   `Authorization: Bearer <token access>`. Aqui no Swagger, clique em
   **Authorize** e cole apenas o token.
4. **Token expirado**: `POST /api/auth/renovar/` com o token `refresh`.
5. **Esqueci minha senha**: `POST /api/auth/redefinir-senha/` com `organizacao`
   e `email`. O usuário recebe por e-mail um link para criar uma nova senha.
6. **Alterar a senha**: `POST /api/auth/alterar-senha/` com `senha_atual` e
   `nova_senha`, já logado.

Cada organização tem seus próprios usuários: o mesmo e-mail pode existir
em organizações diferentes, com senhas diferentes. A organização de cada
requisição é a do usuário logado, nunca um parâmetro enviado pelo cliente.

## Grupos e permissões

As permissões usam os grupos e permissões padrão do Django. Cada usuário
está em um grupo:

| Grupo | Pode |
|-------|------|
| `Administrador` | editar os dados da organização; gerenciar recursos, serviços e disponibilidades; ver todos os agendamentos; confirmar, concluir e cancelar agendamentos |
| `Cliente` | criar e cancelar seus agendamentos; avaliar agendamentos concluídos |

`GET /api/auth/eu/` retorna os `grupos` e as `permissoes` do usuário
(ex.: `api.confirmar_agendamento`), para o app mostrar só as ações permitidas.

## Imagens

A organização (`logo`), os recursos (`foto`), os serviços (`imagem`) e o
usuário logado (`foto`, em `/api/auth/eu/`) podem ter imagem. Para enviar, use `multipart/form-data` no `POST`/`PATCH` do
próprio recurso. As respostas trazem a URL completa da imagem.
Para remover, envie o campo vazio (multipart) ou `null` (JSON).

## Paginação

As listas são paginadas (20 itens por página). Use `?page=2` para as próximas páginas.
A resposta tem o formato `{"count", "next", "previous", "results"}`.

## Erros

- **400**: erro de validação. Erros de campo vêm no formato `{"campo": ["mensagem"]}`;
  os gerais vêm em `detail`, em `non_field_errors` ou em uma lista `["mensagem"]`.
- **401**: token ausente, inválido ou expirado.
- **403**: você não tem permissão para essa ação.
- **404**: o objeto não existe **na sua organização**.
- **429**: muitas requisições; aguarde e tente de novo.
""",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SWAGGER_UI_SETTINGS": {
        "persistAuthorization": True,
    },
}
