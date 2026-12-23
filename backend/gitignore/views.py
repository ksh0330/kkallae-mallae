from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404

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


class GitignoreView(APIView):
    """고른 항목을 하나로 합친 .gitignore 내용. 저장하지 않는다."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        text = request.query_params.get('templates', '')
        keys = list(dict.fromkeys(key.strip() for key in text.split(',') if key.strip()))
        if not keys:
            raise ValidationError({'templates': ['항목을 하나 이상 고르세요.']})
        if len(keys) > MAX_TEMPLATES:
            raise ValidationError({'templates': [f'항목은 {MAX_TEMPLATES}개까지 고를 수 있습니다.']})
        if any(key not in library() for key in keys):
            raise ValidationError({'templates': ['목록에 없는 항목이 있습니다.']})
        content, included = build(keys)
        return Response({'filename': '.gitignore', 'templates': included, 'content': content})


class ProjectSuggestionView(APIView):
    """프로젝트에 맞는 항목과 고른 이유."""

    def get(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        return Response({'project': {'id': project.pk, 'name': project.name}, 'templates': suggest(project)})
