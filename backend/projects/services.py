import re

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.db.models.functions import Length
from django.utils import timezone

from rest_framework import status

from config.exceptions import AppAPIException
from projects.files import DEFAULT_NAME, current_file_set, current_files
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
def create_project(owner, *, name, python_version, platforms, description='', kind=Project.Kind.EXISTING,
                   icon=Project.Icon.FOLDER):
    """프로젝트를 만들고 소유자를 role=owner 멤버로 함께 등록한다."""
    project = Project(
        owner=owner,
        name=name,
        description=description,
        python_version=python_version,
        platforms=platforms,
        kind=kind,
        icon=icon,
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


def add_dependency_file(
    project, content, source=DependencyFile.Source.UPLOAD, *, name='', format='', unread=(), python_version='',
):
    """URL의 인증 정보를 가린 내용을 새 행으로 저장한다. 해시도 가린 내용으로 계산된다."""
    return DependencyFile.objects.create(
        project=project, raw_content=mask_url_credentials(content), source=source, name=name, format=format,
        unread=list(unread), python_version=python_version,
    )


def update_dependency_file(file, content, source, *, name=''):
    """같은 파일의 새 버전. 바꿔도 처음 파일에서 읽지 못한 항목은 여전히 확인하지 못한 것이다."""
    return add_dependency_file(
        file.project, content, source=source, name=name or file.display_name, format=file.format, unread=file.unread,
        python_version=file.python_version)


def upload_dependency_file(project, *, source, name, **values):
    """올린 파일을 저장한다. 분석 결과의 버전을 적용한 파일(source=version)은 지금 첫 파일의 새 버전이다."""
    current = current_file_set(project)
    if source == DependencyFile.Source.VERSION and current:
        return update_dependency_file(current.primary, values['content'], source)
    return add_dependency_file(project, source=source, name=name or DEFAULT_NAME, **values)


def remove_dependency_file(project, dependency_file):
    """지금 쓰는 파일을 묶음에서 뺀다. 기록은 지우지 않으며 되돌리기로 다시 쓸 수 있다."""
    if dependency_file.pk not in {file.pk for file in current_files(project)}:
        raise AppAPIException(
            '지금 쓰는 파일이 아닙니다.', code='NOT_CURRENT_FILE', status_code=status.HTTP_409_CONFLICT)
    DependencyFile.objects.filter(pk=dependency_file.pk).update(removed_at=timezone.now())


@transaction.atomic
def restore_dependency_file(project, dependency_file):
    """지난 파일의 내용을 새 행으로 저장해 최신 파일로 만든다. 지난 기록은 바꾸거나 지우지 않는다."""
    # 승인과 동시에 실행되어 한쪽 변경이 가려지지 않도록 프로젝트를 잠근다.
    Project.objects.select_for_update().get(pk=project.pk)
    files = current_files(project)
    # 이름을 기록하기 전에는 새 파일이 이전 파일을 대신했으므로, 그때의 파일은 그때의 마지막 파일을 대신한다.
    unnamed = next((file.display_name for file in files if not file.name), '')
    name = dependency_file.name or unnamed or dependency_file.display_name
    current = next((file for file in files if file.display_name.casefold() == name.casefold()), None)
    if current and current.content_sha256 == dependency_file.content_sha256:
        raise AppAPIException(
            '지금 쓰는 파일과 내용이 같습니다.', code='SAME_AS_LATEST', status_code=status.HTTP_409_CONFLICT)
    if not count_packages(dependency_file.raw_content):
        raise AppAPIException(
            '읽을 수 있는 패키지가 없는 파일로는 되돌릴 수 없습니다.',
            code='DEPENDENCY_FILE_INVALID', status_code=status.HTTP_409_CONFLICT)
    return update_dependency_file(
        dependency_file, dependency_file.raw_content, DependencyFile.Source.RESTORE, name=name)
