"""값을 비운 .env.example을 만든다. 실제 .env는 읽지 않는다.

이름은 라이브러리가 직접 읽거나 공식 문서에 나오는 것만 넣는다. 확인한 곳을 source에 적는다(2026-12-23 확인).
"""

FILENAME = '.env.example'


def _group(label, source, *names, note=''):
    return {'label': label, 'source': source, 'names': names, 'note': note}


OPENAI = _group('OpenAI API', 'https://github.com/openai/openai-python', 'OPENAI_API_KEY')
ANTHROPIC = _group('Anthropic API', 'https://github.com/anthropics/anthropic-sdk-python', 'ANTHROPIC_API_KEY')
POSTGRES = _group(
    'PostgreSQL 연결', 'https://www.postgresql.org/docs/current/libpq-envars.html',
    'PGHOST', 'PGPORT', 'PGDATABASE', 'PGUSER', 'PGPASSWORD')

# 고른 항목
TEMPLATES = {
    'django': _group(
        'Django 비밀 키', 'https://docs.djangoproject.com/en/stable/howto/deployment/checklist/', 'SECRET_KEY',
        note="settings.py에서 os.environ['SECRET_KEY']로 읽습니다."),
    'vite': _group(
        'Vite', 'https://vite.dev/guide/env-and-mode', 'VITE_API_URL',
        note='VITE_로 시작하는 값은 브라우저에 보이므로 비밀 값을 적지 않습니다.'),
    'rails': _group('Rails', 'https://guides.rubyonrails.org/security.html', 'RAILS_MASTER_KEY'),
}

# 프로젝트에 등록한 패키지(정규화한 이름)
PACKAGES = {
    'flask': _group(
        'Flask 비밀 키', 'https://flask.palletsprojects.com/en/stable/config/', 'FLASK_SECRET_KEY',
        note='app.config.from_prefixed_env()로 읽습니다.'),
    'openai': OPENAI,
    'langchain-openai': OPENAI,
    'anthropic': ANTHROPIC,
    'langchain-anthropic': ANTHROPIC,
    'google-genai': _group('Gemini API', 'https://github.com/googleapis/python-genai', 'GEMINI_API_KEY'),
    'groq': _group('Groq API', 'https://github.com/groq/groq-python', 'GROQ_API_KEY'),
    'tavily-python': _group('Tavily API', 'https://github.com/tavily-ai/tavily-python', 'TAVILY_API_KEY'),
    'langsmith': _group('LangSmith', 'https://github.com/langchain-ai/langsmith-sdk', 'LANGSMITH_API_KEY'),
    'huggingface-hub': _group(
        'Hugging Face', 'https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables', 'HF_TOKEN'),
    'wandb': _group('Weights & Biases', 'https://github.com/wandb/wandb', 'WANDB_API_KEY'),
    'boto3': _group(
        'AWS', 'https://boto3.amazonaws.com/v1/documentation/api/latest/guide/configuration.html',
        'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_DEFAULT_REGION'),
    'dj-database-url': _group('데이터베이스 주소', 'https://github.com/jazzband/dj-database-url', 'DATABASE_URL'),
    'psycopg': POSTGRES,
    'psycopg2': POSTGRES,
    'psycopg2-binary': POSTGRES,
    'sentry-sdk': _group('Sentry', 'https://github.com/getsentry/sentry-python', 'SENTRY_DSN'),
}

# 화면에서 직접 고르는 서비스. 'service:'를 붙여 패키지 이름과 겹치지 않게 한다.
# 공식 문서에서 쓰는 값의 종류를 확인했고, 변수 이름은 정해진 것이 없으면 흔히 쓰는 이름이다(GMS는 이 저장소의 이름).
SERVICES = {
    'service:kakao': _group(
        '카카오', 'https://developers.kakao.com/docs/en/getting-started/security-guideline',
        'KAKAO_REST_API_KEY', 'KAKAO_CLIENT_SECRET', 'KAKAO_JAVASCRIPT_KEY',
        note='JavaScript 키는 브라우저에 공개됩니다. REST API 키와 Client Secret은 서버에만 둡니다.'),
    'service:naver': _group(
        '네이버 로그인과 검색', 'https://developers.naver.com/docs/common/openapiguide/',
        'NAVER_CLIENT_ID', 'NAVER_CLIENT_SECRET', note='Client Secret은 서버에만 둡니다.'),
    'service:naver-map': _group(
        '네이버 지도(NAVER Cloud)', 'https://api.ncloud-docs.com/docs/en/common-naverapi-naverapi',
        'NAVER_MAP_CLIENT_ID', 'NAVER_MAP_CLIENT_SECRET',
        note='지도를 그리는 Client ID는 브라우저에 공개됩니다. Client Secret은 서버에만 둡니다.'),
    'service:google-login': _group(
        '구글 로그인(OAuth)', 'https://developers.google.com/identity/protocols/oauth2',
        'GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET', note='Client Secret은 서버에만 둡니다.'),
    'service:google-maps': _group(
        '구글 지도', 'https://developers.google.com/maps/api-security-best-practices',
        'GOOGLE_MAPS_API_KEY', note='브라우저에서 쓰는 키는 공개되므로 웹 주소와 API를 제한합니다.'),
    'service:gms': _group(
        'GMS', 'https://lab.ssafy.com/yeondyu0219/final-pjt/-/blob/develop/.env.example',
        'GMS_API_KEY', 'GMS_API_BASE_URL', 'GMS_MODEL', note='키는 서버에만 둡니다.'),
}

HEADER = '# 값을 비운 예시 파일입니다. 복사해서 .env를 만들고 값은 .env에만 적으세요.'
EMPTY = '# 고른 항목에서 정해진 이름을 찾지 못했습니다. 코드에서 쓰는 이름을 아래처럼 적으세요.\n# API_KEY='


def build_env_example(templates, packages=(), added=(), removed=()):
    """(내용, 이름 목록). 값은 항상 비어 있다. added는 직접 더한 이름, removed는 뺀 이름이다."""
    groups = [TEMPLATES[key] for key in templates if key in TEMPLATES]
    groups += [group for name, group in {**PACKAGES, **SERVICES}.items() if name in packages]
    parts, names = [HEADER], []
    for group in groups:
        kept = [name for name in group['names'] if name not in names and name not in removed]
        if not kept:
            continue
        names += kept
        comments = [f'# {text}' for text in (group['label'], group['note']) if text]
        parts.append('\n'.join([*comments, *(f'{name}=' for name in kept)]))
    own = [name for name in added if name not in names]
    if own:
        names += own
        parts.append('\n'.join(['# 직접 추가', *(f'{name}=' for name in own)]))
    if not names:
        parts.append(EMPTY)
    return '\n\n'.join(parts) + '\n', names
