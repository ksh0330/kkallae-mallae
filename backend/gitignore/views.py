import re
import zipfile
from io import BytesIO

from django.http import HttpResponse
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404

from .env_example import FILENAME as ENV_FILENAME
from .env_example import PACKAGES, SERVICES, build_env_example
from .library import ALIASES, MAX_TEMPLATES, POPULAR, build, library, source
from .suggestion import suggest


class TemplateListView(APIView):
    """고를 수 있는 항목. 로그인 없이 볼 수 있고, 만료된 토큰이 있어도 막지 않는다."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'source': source(), 'max_templates': MAX_TEMPLATES, 'templates': [
            {
                'key': key, 'name': item['name'], 'category': item['category'],
                'aliases': ALIASES.get(key, []), 'is_popular': key in POPULAR,
            }
            for key, item in library().items()
        ]})


# 폴더 이름 하나만 받는다. 경로나 gitignore 기호는 받지 않는다.
VENV_NAME = re.compile(r'(?!\.+$)[A-Za-z0-9._-]{1,50}')


# 환경 변수 이름만 받는다. '='와 값은 받지 않는다.
ENV_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}')
MAX_ENV_NAMES = 30


def _keys(request, name):
    text = request.query_params.get(name, '')
    return list(dict.fromkeys(key.strip() for key in text.split(',') if key.strip()))


def _build(request):
    """요청에 적힌 항목과 패키지로 만든 두 파일. 아무것도 저장하지 않는다."""
    keys, packages = _keys(request, 'templates'), _keys(request, 'packages')
    added, removed = _keys(request, 'env_add'), _keys(request, 'env_remove')
    if not keys and not packages and not added:
        raise ValidationError({'templates': ['항목을 하나 이상 고르세요.']})
    if len(keys) > MAX_TEMPLATES:
        raise ValidationError({'templates': [f'항목은 {MAX_TEMPLATES}개까지 고를 수 있습니다.']})
    if any(key not in library() for key in keys):
        raise ValidationError({'templates': ['목록에 없는 항목이 있습니다.']})
    if any(name not in PACKAGES and name not in SERVICES for name in packages):
        raise ValidationError({'packages': ['환경 변수 이름을 알지 못하는 패키지가 있습니다.']})
    venv = request.query_params.get('venv', '').strip()
    if venv and not VENV_NAME.fullmatch(venv):
        raise ValidationError({'venv': ['영문, 숫자, 점, 밑줄, 붙임표로 50자까지 적을 수 있습니다.']})
    for field, values in (('env_add', added), ('env_remove', removed)):
        if len(values) > MAX_ENV_NAMES or not all(ENV_NAME.fullmatch(value) for value in values):
            raise ValidationError({field: [f'환경 변수 이름만 {MAX_ENV_NAMES}개까지 적을 수 있습니다. 예: API_KEY']})
    content, included = build(keys, venv)
    env_content, names = build_env_example(included, packages, added, removed)
    return {
        'filename': '.gitignore', 'templates': included, 'content': content,
        'env_example': {'filename': ENV_FILENAME, 'content': env_content, 'names': names},
    }


class GitignoreView(APIView):
    """고른 항목을 하나로 합친 .gitignore와 값을 비운 .env.example의 내용."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(_build(request))


class GitignoreDownloadView(APIView):
    """두 파일을 zip으로 묶는다. 따로 내려받으면 브라우저가 이름 앞의 점을 뺀다."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        result = _build(request)
        buffer = BytesIO()
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
            for file in (result, result['env_example']):
                archive.writestr(file['filename'], file['content'])
        return HttpResponse(buffer.getvalue(), content_type='application/zip', headers={
            'Content-Disposition': 'attachment; filename="gitignore.zip"',
        })


class ProjectSuggestionView(APIView):
    """프로젝트에 맞는 항목과 고른 이유."""

    def get(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        templates, packages = suggest(project)
        return Response({
            'project': {'id': project.pk, 'name': project.name}, 'templates': templates, 'packages': packages})
