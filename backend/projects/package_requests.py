"""패키지 추가 요청의 판정, 승인, 거절, 취소."""

import json
import logging

from django.db import transaction
from django.utils import timezone
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from rest_framework import status as http_status

from analysis.requirements_parser import RequirementsFileError
from analysis.services import evaluate_request
from config.exceptions import AppAPIException
from projects.files import DEFAULT_NAME, current_file_set
from projects.models import DependencyFile, PackageRequest, Project
from projects.requirements_text import apply_requirement, can_pin, pin_requirement
from projects.services import add_dependency_file, update_dependency_file
from projects.validators import find_content_problem

logger = logging.getLogger(__name__)


def _unknown_detail(project, requirement):
    return {
        'schema_version': 1,
        'requirement': requirement,
        'resolved_version': '',
        'verdict': PackageRequest.Verdict.UNKNOWN.value,
        'reasons': [{
            'code': 'LOOKUP_FAILED',
            'package': Requirement(requirement).name,
            'message': '판정하지 못했습니다. 잠시 후 다시 판정해 주세요.',
            'evidence_ids': [],
        }],
        'existing_reasons': [],
        'environments': [
            {'python_version': project.python_version, 'platform': platform, 'status': 'unknown'}
            for platform in project.platforms
        ],
        'alternatives': [],
        'checked_at': timezone.localtime().isoformat(timespec='seconds'),
    }


def evaluate(project, requirement):
    """판정 JSON. 판정에 실패하면 통과로 보이지 않도록 unknown을 돌려준다."""
    # 판정하는 동안 파일이 바뀌어도 알 수 있도록 어느 파일로 판정했는지 함께 남긴다.
    latest = current_file_set(project)
    judged = {
        'dependency_file': latest.pk if latest else None, 'dependency_files': latest.ids if latest else []}
    try:
        detail = evaluate_request(project, latest, requirement)
        if detail['verdict'] not in PackageRequest.Verdict.values:
            raise ValueError(f'알 수 없는 판정: {detail["verdict"]!r}')
        json.dumps(detail)
    except Exception:
        logger.exception('추가 요청 판정 실패 (project=%s)', project.pk)
        return {**_unknown_detail(project, requirement), **judged}
    return {**detail, **judged}


def create_request(project, requester, *, raw_text, requirement, purpose):
    # 외부 조회가 오래 걸릴 수 있으므로 트랜잭션을 열지 않고 판정한다.
    detail = evaluate(project, requirement)
    return PackageRequest.objects.create(
        project=project, requester=requester, raw_text=raw_text, requirement=requirement,
        purpose=purpose, verdict=detail['verdict'], verdict_detail=detail,
    )


def reevaluate_request(package_request):
    """지금 파일과 팀 환경으로 다시 판정해 저장한다. 대기 중인 요청만 할 수 있다."""
    if package_request.status != PackageRequest.Status.PENDING:
        _refuse('이미 처리된 요청입니다.', 'ALREADY_DECIDED')
    detail = evaluate(package_request.project, package_request.requirement)
    # 판정하는 동안 다른 팀원이 처리했으면 그 기록을 바꾸지 않는다.
    updated = PackageRequest.objects.filter(
        pk=package_request.pk, status=PackageRequest.Status.PENDING,
    ).update(verdict=detail['verdict'], verdict_detail=detail)
    if not updated:
        _refuse('이미 처리된 요청입니다.', 'ALREADY_DECIDED')
    package_request.refresh_from_db()
    return package_request


def is_current(package_request, project, latest):
    """판정한 뒤로 의존성 파일과 팀 환경이 그대로인지."""
    detail = package_request.verdict_detail
    judged = [(row['python_version'], row['platform']) for row in detail.get('environments', [])]
    if judged != [(project.python_version, platform) for platform in project.platforms]:
        return False
    if 'dependency_files' in detail:
        return set(detail['dependency_files']) == set(latest.ids if latest else [])
    if 'dependency_file' in detail:
        return detail['dependency_file'] == (latest.pk if latest else None)
    return latest is None or latest.primary.created_at < package_request.created_at  # 파일을 기록하기 전의 판정


def _version_to_record(package_request, latest):
    """버전 없이 요청한 새 패키지를 파일에 적을 때 쓸 버전. 확인한 버전이 없으면 빈 문자열.

    그사이 파일이나 환경이 변경되었으면 지금 기준으로 다시 확인한다. 승인자가 보지 못한 이유가 새로
    나오면 그 버전을 쓰지 않는다.
    """
    project, detail = package_request.project, package_request.verdict_detail
    try:
        if not can_pin(latest.parse() if latest else [], package_request.requirement):
            return ''
    except RequirementsFileError:
        return ''
    if is_current(package_request, project, latest):
        return detail.get('resolved_version', '')
    fresh = evaluate(project, package_request.requirement)
    seen = {(reason['code'], reason['package']) for reason in detail.get('reasons', [])}
    name = canonicalize_name(Requirement(package_request.requirement).name)
    for reason in fresh['reasons']:
        # 이미 파일에 있는 다른 패키지를 판정하지 못한 것은 이 요청의 새 이유가 아니다.
        others_unknown = reason['code'] == 'LOOKUP_FAILED' and reason['package'] != name
        if (reason['code'], reason['package']) not in seen and not others_unknown:
            return ''
    return fresh.get('resolved_version', '')


def _refuse(message, code, status_code=http_status.HTTP_409_CONFLICT):
    raise AppAPIException(message, code=code, status_code=status_code)


def decide_request(package_request, user, *, status, note=''):
    """승인하거나 거절한다. 승인하면 새 DependencyFile도 함께 만든다."""
    latest, version = None, ''
    project = package_request.project
    if (
        status == PackageRequest.Status.APPROVED and package_request.status == PackageRequest.Status.PENDING
        and can_approve(package_request, user, project.members.count())
    ):
        # 외부 조회가 필요할 수 있으므로 트랜잭션을 열기 전에 확인한다.
        latest = current_file_set(project)
        version = _version_to_record(package_request, latest)
    return _decide(package_request, user, status, note, latest, version)


@transaction.atomic
def _decide(package_request, user, status, note, checked_file, version):
    # 조건부 UPDATE를 먼저 실행해 동시에 들어온 처리 중 하나만 성공하게 한다.
    # 아래에서 거부되면 트랜잭션과 함께 되돌아간다.
    updated = PackageRequest.objects.filter(
        pk=package_request.pk, status=PackageRequest.Status.PENDING,
    ).update(status=status, decided_by=user, decision_note=note, decided_at=timezone.now())
    if not updated:
        _refuse('이미 처리된 요청입니다.', 'ALREADY_DECIDED')

    if status == PackageRequest.Status.APPROVED:
        _approve(package_request, user, checked_file, version)
    package_request.refresh_from_db()
    return package_request


def _approve(package_request, user, checked_file, version):
    if package_request.verdict == PackageRequest.Verdict.BLOCK:
        _refuse('차단된 요청은 승인할 수 없습니다.', 'REQUEST_BLOCKED')
    # 서로 다른 요청이 동시에 승인되어 한쪽 변경이 사라지지 않도록 프로젝트를 잠근다.
    project = Project.objects.select_for_update().get(pk=package_request.project_id)
    if not can_approve(package_request, user, project.members.count()):
        _refuse(
            '내가 올린 요청은 다른 팀원이 승인해야 합니다.', 'SELF_APPROVAL_NOT_ALLOWED',
            http_status.HTTP_403_FORBIDDEN,
        )
    latest = current_file_set(project)
    requirement = package_request.requirement
    # 확인하는 동안 다른 요청이 승인되었으면 그 버전은 확인한 조합이 아니므로 적지 않는다.
    if version and (latest and latest.ids) == (checked_file and checked_file.ids):
        requirement = pin_requirement(requirement, version)
    # 여러 파일에 적힌 패키지이면 서로 어긋나지 않도록 모두 바꾼다. 처음 넣는 패키지는 한 파일에만 더한다.
    name = canonicalize_name(Requirement(requirement).name)
    try:
        targets = (latest.files_with(name) or [latest.main]) if latest else []
        contents = [apply_requirement(file.raw_content, requirement) for file in targets]
    except RequirementsFileError as exc:
        _refuse(str(exc), 'DEPENDENCY_FILE_INVALID')
    if not targets:
        contents = [apply_requirement('', requirement)]
    for content in contents:
        problem = find_content_problem(content)
        if problem:
            _refuse(f'승인하면 파일 제한을 넘습니다. {problem[0]}', 'DEPENDENCY_FILE_INVALID')
    if not targets:
        add_dependency_file(project, contents[0], source=DependencyFile.Source.REQUEST, name=DEFAULT_NAME)
    for file, content in reversed(list(zip(targets, contents))):  # 파일의 순서를 유지한다
        update_dependency_file(file, content, DependencyFile.Source.REQUEST)


def can_cancel(package_request, user, project):
    """요청한 사람과 프로젝트 소유자만 취소할 수 있다."""
    return user.pk in (package_request.requester_id, project.owner_id)


def cancel_request(package_request, user):
    """대기 중인 요청을 취소한다. 기록은 지우지 않고, 취소한 사람과 시각을 decided_by와 decided_at에 남긴다."""
    if not can_cancel(package_request, user, package_request.project):
        _refuse('요청한 사람과 프로젝트 소유자만 취소할 수 있습니다.', 'CANCEL_NOT_ALLOWED', http_status.HTTP_403_FORBIDDEN)
    # 동시에 승인되었으면 그 결정을 바꾸지 않는다.
    updated = PackageRequest.objects.filter(
        pk=package_request.pk, status=PackageRequest.Status.PENDING,
    ).update(status=PackageRequest.Status.CANCELLED, decided_by=user, decided_at=timezone.now())
    if not updated:
        _refuse('이미 처리된 요청입니다.', 'ALREADY_DECIDED')
    package_request.refresh_from_db()
    return package_request


def can_approve(package_request, user, member_count):
    """팀원이 둘 이상이면 요청자 본인은 승인할 수 없다. 차단된 요청은 아무도 승인할 수 없다."""
    if package_request.verdict == PackageRequest.Verdict.BLOCK:
        return False
    return member_count < 2 or package_request.requester_id != user.pk
