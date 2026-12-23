"""Django settings for DepVerdict backend."""

import os
import sys
from pathlib import Path

from corsheaders.defaults import default_headers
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
if not DEBUG and SECRET_KEY in ('', 'change-me'):
    # 저장소에 공개된 값(.env.example의 예시 포함)으로 배포되지 않게 한다.
    raise ImproperlyConfigured('DJANGO_DEBUG=False이면 DJANGO_SECRET_KEY를 직접 만든 값으로 설정해야 합니다.')
if not SECRET_KEY:
    SECRET_KEY = 'django-insecure-dev-only-change-before-production'
ALLOWED_HOSTS = _get_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1')
# Render가 서비스마다 자동으로 넣어 주는 주소
if os.getenv('RENDER_EXTERNAL_HOSTNAME'):
    ALLOWED_HOSTS.append(os.environ['RENDER_EXTERNAL_HOSTNAME'])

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
    'reports',
    'gitignore',
]

MIDDLEWARE = [
    # 다른 미들웨어가 헤더를 복사해 두기 전에 AI 키를 꺼내야 하므로 맨 앞에 둔다.
    'explanations.own_key.OwnKeyMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

if not DEBUG:
    # 관리자 화면의 CSS를 별도 웹 서버 없이 보낸다. SecurityMiddleware 바로 다음이어야 한다.
    MIDDLEWARE.insert(MIDDLEWARE.index('django.middleware.security.SecurityMiddleware') + 1, 'whitenoise.middleware.WhiteNoiseMiddleware')

# 개발 모드의 오류 화면에서도 비밀 값을 가린다.
DEFAULT_EXCEPTION_REPORTER_FILTER = 'config.debug.AlwaysHideSecrets'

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

# 로컬은 SQLite(D-002), 배포는 DATABASE_URL의 PostgreSQL을 쓴다.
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
if os.getenv('DATABASE_URL'):
    # 배포용 패키지(requirements-prod.txt)라서 로컬에서는 불러오지 않는다.
    import dj_database_url

    DATABASES['default'] = dj_database_url.config(
        conn_max_age=60,
        conn_health_checks=True,  # 쉬는 동안 DB가 끊은 연결을 다시 쓰지 않는다.
        disable_server_side_cursors=True,  # 연결 풀러(PgBouncer) 주소로도 동작하게 한다.
    )

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    # 최소 길이와 조합 수는 accounts/signup_rules.json에서 바꾼다.
    {'NAME': 'accounts.validators.PasswordRuleValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
]

LANGUAGE_CODE = 'ko-kr'
TIME_ZONE = 'Asia/Seoul'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CORS (Vue 3 Vite 개발 서버)
CORS_ALLOWED_ORIGINS = _get_list('CORS_ALLOWED_ORIGINS', 'http://localhost:5173')
CORS_ALLOW_CREDENTIALS = True
# 사용자가 가져온 AI 키를 AI 요청에만 실어 보내는 헤더
CORS_ALLOW_HEADERS = [*default_headers, 'x-ai-provider', 'x-ai-model', 'x-ai-key']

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
# PyPI·OSV의 성공한 응답을 서버 메모리에 두고 다시 쓰는 시간(초). 0이면 매번 조회한다.
# 테스트는 앞 테스트의 가짜 응답이 남지 않도록 기본으로 끈다.
EXTERNAL_CACHE_SECONDS = int(os.getenv('EXTERNAL_CACHE_SECONDS') or (0 if sys.argv[1:2] == ['test'] else 300))
# PyPI 응답은 수 MB일 수 있어 보관 개수를 제한한다.
CACHES = {'default': {
    'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    'OPTIONS': {'MAX_ENTRIES': 100},
}, 'limits': {
    # 요청 횟수는 따로 센다. 위 저장소에 두면 큰 응답에 밀려 지워진다.
    'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    'LOCATION': 'limits',
    'OPTIONS': {'MAX_ENTRIES': 10000},
}}

# 요청 횟수 제한(config/throttles.py). 로컬 개발과 테스트에서는 끈다.
REQUEST_LIMITS_ENABLED = _get_bool('REQUEST_LIMITS_ENABLED', default=not DEBUG)
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = ['config.throttles.RequestLimitThrottle']
# 접속 주소를 알려 주는 헤더. Render에서만 믿는다. 다른 곳에서는 방문자가 꾸며 보낼 수 있다.
CLIENT_ADDRESS_HEADER = 'HTTP_CF_CONNECTING_IP' if os.getenv('RENDER_EXTERNAL_HOSTNAME') else ''

GMS_API_KEY = os.getenv('GMS_API_KEY', '')
GMS_API_BASE_URL = os.getenv('GMS_API_BASE_URL', '')
GMS_MODEL = os.getenv('GMS_MODEL', '')
# 모델이 답하기 전에 생각하는 정도. 낮을수록 빨리 답한다. 비우면 보내지 않는다.
# 이 값을 받지 않는 모델도 있어, 정하지 않았으면 gpt-6 계열에만 low를 보낸다.
GMS_REASONING_EFFORT = os.getenv('GMS_REASONING_EFFORT', 'low' if GMS_MODEL.startswith('gpt-6') else '')

# AI 설명. 켜지 않으면 GMS를 호출하지 않는다. 횟수는 매일 0시(TIME_ZONE)에 초기화한다.
AI_EXPLANATION_ENABLED = _get_bool('AI_EXPLANATION_ENABLED', default=False)
AI_EXPLANATION_TIMEOUT_SECONDS = int(os.getenv('AI_EXPLANATION_TIMEOUT_SECONDS') or 30)
AI_EXPLANATION_USER_DAILY_LIMIT = int(os.getenv('AI_EXPLANATION_USER_DAILY_LIMIT') or 50)
AI_EXPLANATION_DAILY_LIMIT = int(os.getenv('AI_EXPLANATION_DAILY_LIMIT') or 500)

# 배포 설정. 로컬(DJANGO_DEBUG=True)에는 적용하지 않는다.
if not DEBUG:
    STORAGES = {
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
    }
    # HTTPS는 호스팅의 프록시가 처리하고 원래 프로토콜을 이 헤더로 알려 준다.
    # 프록시 없이 직접 여는 서버라면 DJANGO_BEHIND_PROXY=False로 바꾼다.
    if _get_bool('DJANGO_BEHIND_PROXY', default=True):
        SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = _get_bool('DJANGO_SSL_REDIRECT', default=True)
    SECURE_REDIRECT_EXEMPT = [r'^api/health/$']  # 호스팅 내부의 상태 확인은 HTTP로 온다.
    SECURE_HSTS_SECONDS = int(os.getenv('DJANGO_HSTS_SECONDS') or 3600)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    CSRF_TRUSTED_ORIGINS = _get_list('DJANGO_CSRF_TRUSTED_ORIGINS')
    # 기본 설정은 DEBUG=False에서 오류를 출력하지 않아 원인을 알 수 없다.
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'handlers': {'console': {'class': 'logging.StreamHandler'}},
        'root': {'handlers': ['console'], 'level': 'WARNING'},
    }
