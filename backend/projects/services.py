import re

from django.db import transaction

from projects.models import DependencyFile, Project, ProjectMember

# URL의 "사용자:비밀번호@" 부분. 경로의 "@버전"은 해당하지 않는다.
# pip처럼 줄 이어쓰기(\ + 개행), 이스케이프, 따옴표 안의 공백도 인증 정보로 본다.
_URL_CREDENTIALS = re.compile(
    r"""(["'][a-z][a-z0-9+.\-]{0,30}://)(?:\\\r?\n|\\.|[^"'/?#\r\n\\])*@"""
    r"""|(\b[a-z][a-z0-9+.\-]{0,30}://)(?:\\\r?\n|\\.|[^\s/?#\\])*@""",
    re.IGNORECASE,
)


@transaction.atomic
def create_project(owner, *, name, python_version, platforms, description=''):
    """프로젝트를 만들고 소유자를 role=owner 멤버로 함께 등록한다."""
    project = Project(
        owner=owner,
        name=name,
        description=description,
        python_version=python_version,
        platforms=platforms,
    )
    project.full_clean()
    project.save()
    ProjectMember.objects.create(project=project, user=owner, role=ProjectMember.Role.OWNER)
    return project


def mask_url_credentials(content):
    return _URL_CREDENTIALS.sub(lambda match: f'{match[1] or match[2]}***@', content)


def add_dependency_file(project, content, source=DependencyFile.Source.UPLOAD):
    """URL의 인증 정보를 가린 내용을 새 행으로 저장한다. 해시도 가린 내용으로 계산된다."""
    return DependencyFile.objects.create(
        project=project, raw_content=mask_url_credentials(content), source=source,
    )
