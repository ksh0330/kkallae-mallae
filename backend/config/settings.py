"""Django settings for DepVerdict backend."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

# backend/ 디렉터리와 저장소 루트 경로
BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent

# 루트 .env 우선 로드, 없을 경우 backend/.env 보조 로드 (NF1202)
if (REPO_ROOT / '.env').exists():
    load_dotenv(REPO_ROOT / '.env')
elif (BASE_DIR / '.env').exists():
    load_dotenv(BASE_DIR / '.env')


def _get_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _get_list(name: str, default: str = '') -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(',') if item.strip()]


DEBUG = _get_bool('DJANGO_DEBUG', default=True)
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    if not DEBUG:
        # 저장소에 공개된 개발용 값으로 배포되지 않게 한다.
        raise ImproperlyConfigured('DJANGO_DEBUG=False이면 DJANGO_SECRET_KEY를 설정해야 합니다.')
    SECRET_KEY = 'django-insecure-dev-only-change-before-production'
ALLOWED_HOSTS = _get_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'corsheaders',
    'rest_framework',
    'rest_framework.authtoken',
    # Local apps — 김승현 담당
    'accounts',
    'projects',
    'community',
    'explanations',
    # Local apps — 하연주 담당
    'packages',
    'vulnerabilities',
    'analysis',
    'recommendations',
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

ROOT_URLCONF = 'config.urls'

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

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# 초기 개발 SQLite 사용 (D-002)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {
            # 트랜잭션을 시작할 때 쓰기 잠금을 잡는다. 기본값(DEFERRED)은 읽은 뒤에 쓰려는 요청이 겹치면
            # 기다리지 않고 바로 "database is locked"로 실패한다.
            'transaction_mode': 'IMMEDIATE',
            'timeout': 20,
        },
    }
}

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'ko-kr'
TIME_ZONE = 'Asia/Seoul'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CORS (Vue 3 Vite 개발 서버)
CORS_ALLOWED_ORIGINS = _get_list('CORS_ALLOWED_ORIGINS', 'http://localhost:5173')
CORS_ALLOW_CREDENTIALS = True

# DRF 공통 설정 (DRF TokenAuthentication + 기본 IsAuthenticated + 표준 오류 포맷)
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'EXCEPTION_HANDLER': 'config.exceptions.custom_exception_handler',
}

# 외부 API / GMS 설정 (서버 전용, .env 관리)
PYPI_BASE_URL = os.getenv('PYPI_BASE_URL', 'https://pypi.org')
OSV_API_BASE_URL = os.getenv('OSV_API_BASE_URL', 'https://api.osv.dev')
EXTERNAL_API_TIMEOUT_SECONDS = int(os.getenv('EXTERNAL_API_TIMEOUT_SECONDS', '10'))

GMS_API_KEY = os.getenv('GMS_API_KEY', '')
GMS_API_BASE_URL = os.getenv('GMS_API_BASE_URL', '')
GMS_MODEL = os.getenv('GMS_MODEL', '')

# AI 설명. 켜지 않으면 GMS를 호출하지 않는다. 횟수는 최근 24시간 기준이다.
AI_EXPLANATION_ENABLED = _get_bool('AI_EXPLANATION_ENABLED', default=False)
AI_EXPLANATION_TIMEOUT_SECONDS = int(os.getenv('AI_EXPLANATION_TIMEOUT_SECONDS') or 30)
AI_EXPLANATION_USER_DAILY_LIMIT = int(os.getenv('AI_EXPLANATION_USER_DAILY_LIMIT') or 20)
AI_EXPLANATION_DAILY_LIMIT = int(os.getenv('AI_EXPLANATION_DAILY_LIMIT') or 200)
