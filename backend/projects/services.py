import re

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.db.models.functions import Length

from rest_framework import status

from config.exceptions import AppAPIException
from projects.models import DependencyFile, Project, ProjectMember
from projects.requirements_text import count_packages

MAX_MEMBERS = 6  # 소유자를 포함한 프로젝트 인원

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


@transaction.atomic
def add_member(project, user):
    # 동시에 추가해도 인원을 넘지 않도록 프로젝트를 잠근다.
    Project.objects.select_for_update().get(pk=project.pk)
    if project.members.filter(user=user).exists():
        raise AppAPIException(
            '이미 프로젝트에 속한 사용자입니다.', code='ALREADY_MEMBER', status_code=status.HTTP_409_CONFLICT)
    if project.members.count() >= MAX_MEMBERS:
        raise AppAPIException(
            f'프로젝트 팀원은 팀장을 포함해 최대 {MAX_MEMBERS}명입니다.',
            code='TEAM_FULL', status_code=status.HTTP_409_CONFLICT)
    return ProjectMember.objects.create(project=project, user=user)


def find_member_candidates(project, query, limit=8):
    """팀원으로 추가할 수 있는 사용자. 사용자명은 일부만 맞아도 찾고, 이메일은 전체가 같아야 찾는다.

    이메일을 일부만으로 찾게 하면 글자를 바꿔 가며 다른 사람의 주소를 알아낼 수 있다.
    """
    return (
        get_user_model().objects
        .filter(Q(username__icontains=query) | Q(email__iexact=query), is_active=True)
        .exclude(project_memberships__project=project)
        .order_by(Length('username'), 'username')[:limit]  # 똑같은 이름이 먼저 나온다
    )


def mask_url_credentials(content):
    return _URL_CREDENTIALS.sub(lambda match: f'{match[1] or match[2]}***@', content)


def add_dependency_file(project, content, source=DependencyFile.Source.UPLOAD, *, format='', unread=(), python_version=''):
    """URL의 인증 정보를 가린 내용을 새 행으로 저장한다. 해시도 가린 내용으로 계산된다."""
    return DependencyFile.objects.create(
        project=project, raw_content=mask_url_credentials(content), source=source,
        format=format, unread=list(unread), python_version=python_version,
    )


@transaction.atomic
def restore_dependency_file(project, dependency_file):
    """지난 파일의 내용을 새 행으로 저장해 최신 파일로 만든다. 지난 기록은 바꾸거나 지우지 않는다."""
    # 승인과 동시에 실행되어 한쪽 변경이 가려지지 않도록 프로젝트를 잠근다.
    Project.objects.select_for_update().get(pk=project.pk)
    if project.dependency_files.first().content_sha256 == dependency_file.content_sha256:
        raise AppAPIException(
            '지금 쓰는 파일과 내용이 같습니다.', code='SAME_AS_LATEST', status_code=status.HTTP_409_CONFLICT)
    if not count_packages(dependency_file.raw_content):
        raise AppAPIException(
            '읽을 수 있는 패키지가 없는 파일로는 되돌릴 수 없습니다.',
            code='DEPENDENCY_FILE_INVALID', status_code=status.HTTP_409_CONFLICT)
    return add_dependency_file(
        project, dependency_file.raw_content, source=DependencyFile.Source.RESTORE,
        format=dependency_file.format, unread=dependency_file.unread, python_version=dependency_file.python_version)
