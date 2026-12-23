"""requirements 줄마다 PyPI와 OSV를 조회해 항목 상태를 정한다(ERD의 AnalysisItem 상태 조합).

DB에 저장하지 않는다. no_known_vulnerabilities는 모든 조회가 성공하고 PyPI에서 버전을 확인했을 때만
사용한다. 알려진 취약점이 없다는 뜻이며 안전 보증이 아니다.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime

from packages.external import ExternalAPIError, fetch_all
from packages.pypi import PypiProject, Release, fetch_project
from vulnerabilities import osv
from vulnerabilities.judgement import AFFECTED, UNKNOWN

from .requirements_parser import VALID, RequirementLine

# 외부 서비스가 느려도 동기 요청이 끝나도록 두는 전체 조회 시간(초).
LOOKUP_SECONDS = 30

NOT_QUERIED = 'not_queried'
NOT_EVALUATED = 'not_evaluated'
NO_KNOWN = 'no_known_vulnerabilities'


@dataclass(frozen=True)
class CheckedLine:
    line: RequirementLine
    query_status: str = NOT_QUERIED  # not_queried / success / partial / failed
    security_status: str = NOT_EVALUATED  # not_evaluated / affected / unknown / no_known_vulnerabilities
    error_code: str = ''
    findings: list = field(default_factory=list)
    project: PypiProject | None = None
    release: Release | None = None
    checked_at: datetime | None = None
    stored_checked_at: datetime | None = None  # OSV에 연결하지 못해 저장된 자료를 썼으면 그 자료를 확인한 시각


def _check(line, project, result):
    release, pypi_error = None, ''
    if isinstance(project, ExternalAPIError):
        project, pypi_error = None, 'pypi_check_failed'
    elif project is None:
        pypi_error = 'package_not_found'
    else:
        release = project.find(line.pinned_version)
        if release is None:
            pypi_error = 'version_not_found'

    query_status = result.status
    if query_status == osv.SUCCESS and pypi_error == 'pypi_check_failed':
        query_status = osv.PARTIAL

    if any(finding.judgement == AFFECTED for finding in result.findings):
        security_status = AFFECTED
    elif result.findings or pypi_error or query_status != osv.SUCCESS:
        security_status = UNKNOWN
    else:
        security_status = NO_KNOWN

    # 둘 다 실패하면 취약점 조회 실패를 먼저 알린다. PyPI에 없다는 확인 결과는 실패보다 앞선다.
    missing = pypi_error in ('package_not_found', 'version_not_found')
    return CheckedLine(
        line=line, query_status=query_status, security_status=security_status,
        error_code=pypi_error if missing else result.error_code or pypi_error,
        findings=result.findings, project=project, release=release, checked_at=result.checked_at,
        stored_checked_at=result.stored_checked_at,
    )


def check_lines(lines, source=None):
    """입력 순서를 유지한 CheckedLine 목록. 버전이 지정되지 않은 줄은 조회하지 않는다.

    source를 주면 그 OSV 조회 결과와 제한 시간을 함께 쓴다.
    """
    pins = [(line.normalized_name, line.pinned_version) for line in lines if line.input_status == VALID]
    if not pins:
        return [CheckedLine(line) for line in lines]
    source = source or osv.Source(time.monotonic() + LOOKUP_SECONDS)
    deadline = source.deadline
    # PyPI가 느려도 OSV 조회 시간을 빼앗지 않도록 함께 실행한다. DB는 현재 스레드에서만 쓴다.
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(fetch_all, lambda name: fetch_project(name, deadline), [name for name, _ in pins])
        results = source.lookup(pins)
        projects = pending.result()
    return [
        _check(line, projects[line.normalized_name], results[(line.normalized_name, line.pinned_version)])
        if line.input_status == VALID else CheckedLine(line)
        for line in lines
    ]
