"""패키지 추가 요청의 판정, 승인, 거절."""

import json
import logging

from django.db import transaction
from django.utils import timezone
from packaging.requirements import Requirement
from rest_framework import status as http_status

from analysis.requirements_parser import RequirementsFileError
from analysis.services import evaluate_request
from config.exceptions import AppAPIException
from projects.models import DependencyFile, PackageRequest, Project
from projects.requirements_text import apply_requirement
from projects.services import add_dependency_file
from projects.validators import find_content_problem

logger = logging.getLogger(__name__)


def _unknown_detail(project, requirement):
    return {
        'schema_version': 1,
        'requirement': requirement,
        'verdict': PackageRequest.Verdict.UNKNOWN.value,
        'reasons': [{
            'code': 'LOOKUP_FAILED',
            'package': Requirement(requirement).name,
            'message': '판정하지 못했습니다. 문제가 없다는 뜻이 아닙니다.',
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
    try:
        detail = evaluate_request(project, project.dependency_files.first(), requirement)
        if detail['verdict'] not in PackageRequest.Verdict.values:
            raise ValueError(f'알 수 없는 판정: {detail["verdict"]!r}')
        json.dumps(detail)
    except Exception:
        logger.exception('추가 요청 판정 실패 (project=%s)', project.pk)
        return _unknown_detail(project, requirement)
    return detail


def create_request(project, requester, *, raw_text, requirement, purpose):
    # 외부 조회가 오래 걸릴 수 있으므로 트랜잭션을 열지 않고 판정한다.
    detail = evaluate(project, requirement)
    return PackageRequest.objects.create(
        project=project, requester=requester, raw_text=raw_text, requirement=requirement,
        purpose=purpose, verdict=detail['verdict'], verdict_detail=detail,
    )


def _refuse(message, code, status_code=http_status.HTTP_409_CONFLICT):
    raise AppAPIException(message, code=code, status_code=status_code)


@transaction.atomic
def decide_request(package_request, user, *, status, note=''):
    """승인하거나 거절한다. 승인하면 새 DependencyFile도 함께 만든다."""
    # 조건부 UPDATE를 먼저 실행해 동시에 들어온 처리 중 하나만 성공하게 한다.
    # 아래에서 거부되면 트랜잭션과 함께 되돌아간다.
    updated = PackageRequest.objects.filter(
        pk=package_request.pk, status=PackageRequest.Status.PENDING,
    ).update(status=status, decided_by=user, decision_note=note, decided_at=timezone.now())
    if not updated:
        _refuse('이미 처리된 요청입니다.', 'ALREADY_DECIDED')

    if status == PackageRequest.Status.APPROVED:
        _approve(package_request, user)
    package_request.refresh_from_db()
    return package_request


def _approve(package_request, user):
    if package_request.verdict == PackageRequest.Verdict.BLOCK:
        _refuse('차단된 요청은 승인할 수 없습니다.', 'REQUEST_BLOCKED')
    # 서로 다른 요청이 동시에 승인되어 한쪽 변경이 사라지지 않도록 프로젝트를 잠근다.
    project = Project.objects.select_for_update().get(pk=package_request.project_id)
    if not can_approve(package_request, user, project.members.count()):
        _refuse(
            '내가 올린 요청은 다른 팀원이 승인해야 합니다.', 'SELF_APPROVAL_NOT_ALLOWED',
            http_status.HTTP_403_FORBIDDEN,
        )
    latest = project.dependency_files.first()
    try:
        content = apply_requirement(latest.raw_content if latest else '', package_request.requirement)
    except RequirementsFileError as exc:
        _refuse(str(exc), 'DEPENDENCY_FILE_INVALID')
    problem = find_content_problem(content)
    if problem:
        _refuse(f'승인하면 파일 제한을 넘습니다. {problem[0]}', 'DEPENDENCY_FILE_INVALID')
    add_dependency_file(project, content, source=DependencyFile.Source.REQUEST)


def can_approve(package_request, user, member_count):
    """팀원이 둘 이상이면 요청자 본인은 승인할 수 없다. 차단된 요청은 아무도 승인할 수 없다."""
    if package_request.verdict == PackageRequest.Verdict.BLOCK:
        return False
    return member_count < 2 or package_request.requester_id != user.pk
