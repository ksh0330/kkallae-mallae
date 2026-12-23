"""분석 실행과 추가 요청 판정. 함수와 반환 형식은 docs/team-plan.md 5절의 계약이다."""

import time
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from packaging.specifiers import SpecifierSet
from rest_framework.exceptions import ValidationError

from packages.external import ExternalAPIError
from packages.models import Package
from packages.popularity import similar_popular_name
from packages.pypi import fetch_project
from packages.versions import parse_version
from projects.files import as_file_set
from recommendations.similarity import suggest
from vulnerabilities.judgement import JUDGEMENT_VERSION
from vulnerabilities.models import Vulnerability
from vulnerabilities.osv import VERSION_QUERY, Source
from vulnerabilities.store import store_checked, store_findings

from .conflicts import find_conflicts
from .lookup import LOOKUP_SECONDS, check_lines
from .models import AnalysisItem, AnalysisRun, Finding
from .requirements_parser import VALID, VERSION_NOT_PINNED, RequirementsFileError, parse_requirements
from .resolver import (
    CONFLICT, RESOLVED, UNKNOWN, plans_and_current, requirement_text, solve_all, usable_lines,
)
from .transitive import check_transitive
from .unpinned import check_unpinned

PLAN_SECONDS = 45
REQUEST_SECONDS = 40
NEW_RELEASE_DAYS = 7

# 추가 요청의 이유 코드와 결과. 앞에 있을수록 먼저 보여준다.
VERDICTS = {
    'NOT_FOUND': 'block', 'MALICIOUS': 'block',
    'CONFLICT': 'review', 'VULNERABLE': 'review', 'TOO_NEW': 'review', 'SIMILAR_NAME': 'review',
    'NO_WHEEL': 'unknown', 'LOOKUP_FAILED': 'unknown',
}


def _check_file(project, dependency_file):
    if dependency_file is not None and dependency_file.project_id != project.pk:
        raise ValueError('다른 프로젝트의 의존성 파일입니다.')


def project_environments(project):
    return [(project.python_version, platform) for platform in project.platforms]


def _evidence(finding, version, checked_at, references):
    """분석 당시 근거의 사본. versions 목록은 길어서 일치한 값만 남긴다."""
    parsed = parse_version(version)
    return {
        'schema_version': 1, 'osv_id': finding.osv_id, 'aliases': finding.aliases, 'summary': finding.summary,
        'osv_modified_at': finding.modified_at.isoformat(), 'queried_at': checked_at.isoformat(),
        'severity_source': 'database_specific.severity' if finding.severity else '',
        'matched_by': finding.matched_by, 'unevaluated_reasons': finding.unevaluated,
        'api_local_mismatch': finding.api_local_mismatch,
        'affected': [
            {
                'package': item.get('package'), 'ranges': item.get('ranges') or [],
                'versions': [v for v in item.get('versions') or [] if v == version or parse_version(v) == parsed],
            } for item in finding.affected
        ],
        'fixed_versions': finding.fixed_versions, 'candidate_checks': [],
        'references': references,
    }


def _queried_at(finding, item):
    """이 근거를 OSV에서 확인한 시각. 저장된 자료를 썼으면 그 자료의 시각이다."""
    if item.stored_checked_at and VERSION_QUERY not in finding.matched_by:
        return item.stored_checked_at
    return item.checked_at


def _save_items(run, checked):
    packages = dict(Package.objects.filter(
        normalized_name__in={item.line.normalized_name for item in checked},
    ).values_list('normalized_name', 'pk'))
    items = AnalysisItem.objects.bulk_create([
        AnalysisItem(
            analysis_run=run, line_number=item.line.line_number, raw_line=item.line.raw_line,
            package_name=item.line.package_name, normalized_name=item.line.normalized_name,
            package_id=packages.get(item.line.normalized_name), specifier=item.line.specifier,
            environment_marker=item.line.environment_marker, pinned_version=item.line.pinned_version,
            input_status=item.line.input_status, query_status=item.query_status,
            security_status=item.security_status, error_code=item.error_code, checked_at=item.checked_at,
            stored_checked_at=item.stored_checked_at,
        ) for item in checked
    ])
    references = dict(Vulnerability.objects.filter(
        pk__in={finding.osv_id for item in checked for finding in item.findings},
    ).values_list('osv_id', 'references'))
    Finding.objects.bulk_create([
        Finding(
            analysis_item=row, vulnerability_id=finding.osv_id, judgement=finding.judgement,
            severity=finding.severity, evidence=_evidence(
                finding, item.line.pinned_version, _queried_at(finding, item), references[finding.osv_id]),
        ) for row, item in zip(items, checked) for finding in item.findings
    ])


def run_analysis(project, dependency_file):
    """AnalysisRun을 만들어 반환한다. 분석할 수 없는 파일이면 status가 failed이다.

    dependency_file은 DependencyFile 하나나 함께 분석할 묶음(projects.files.FileSet)이다.
    외부 조회를 모두 마친 뒤 짧은 트랜잭션으로 저장한다. 조회 실패나 미고정 버전이 있으면 partial이다.
    """
    _check_file(project, dependency_file)
    files = as_file_set(dependency_file)
    run = AnalysisRun(
        project=project, dependency_file=files.primary, snapshot_content=files.raw_content, files=files.snapshot(),
        environment={'python_version': project.python_version, 'platforms': project.platforms},
        judgement_version=JUDGEMENT_VERSION,
        previous_run=AnalysisRun.objects.filter(
            project=project, status__in=[AnalysisRun.Status.COMPLETED, AnalysisRun.Status.PARTIAL],
        ).first(),
    )
    checked, source = [], None
    try:
        lines = files.parse()
        if not lines:
            raise RequirementsFileError('no_requirements', '분석할 패키지가 없습니다.')
    except RequirementsFileError as exc:
        run.status, run.error_code = AnalysisRun.Status.FAILED, exc.code
    else:
        source = Source(time.monotonic() + LOOKUP_SECONDS)
        checked = check_lines(lines, source)
        source.deadline = time.monotonic() + PLAN_SECONDS
        environments = project_environments(project)
        run.plans, current = plans_and_current(
            lines, environments, source, source.deadline, incomplete_input=files.has_unread_packages)
        run.conflicts = find_conflicts(files, lines, environments, current, run.plans)
        run.unpinned = check_unpinned(lines, environments, source, source.deadline)
        run.transitive = check_transitive(lines, current, source)
        unconfirmed = {AnalysisItem.SecurityStatus.UNKNOWN, AnalysisItem.SecurityStatus.NOT_EVALUATED}
        run.status = (
            AnalysisRun.Status.PARTIAL
            if files.has_unread_packages or any(
                item.security_status in unconfirmed or item.stored_checked_at for item in checked)
            else AnalysisRun.Status.COMPLETED
        )
    run.completed_at = timezone.now()
    with transaction.atomic():
        saved = store_checked(source) if source else set()
        store_findings([
            finding for item in checked for finding in item.findings if finding.osv_id not in saved])
        run.save()
        _save_items(run, checked)
    return run


def _parse_request(requirement):
    try:
        lines = parse_requirements(requirement) if isinstance(requirement, str) else []
    except RequirementsFileError:
        lines = []
    if len(lines) != 1 or lines[0].input_status not in (VALID, VERSION_NOT_PINNED):
        raise ValidationError({'requirement': ['패키지 이름과 버전 조건 한 줄만 입력하세요. 예: python-jose==3.3.0']})
    return lines[0]


def existing_lines(dependency_file, name):
    """(요청 패키지를 뺀 기존 줄, 해석하지 못한 줄이 있는지)"""
    try:
        lines = as_file_set(dependency_file).parse() if dependency_file else []
    except RequirementsFileError:
        return [], True
    usable = usable_lines(lines)
    unread = len(usable) != len(lines) or bool(dependency_file and as_file_set(dependency_file).has_unread_packages)
    return [line for line in usable if line.normalized_name != name], unread


def _conflicts_before(dependency_file, environments, deadline):
    """요청을 넣지 않은 파일도 이 환경 모두에서 조합이 없는지. 요청한 패키지의 탓으로 알리지 않기 위해 확인한다."""
    try:
        lines = usable_lines(as_file_set(dependency_file).parse()) if dependency_file else []
    except RequirementsFileError:
        return False
    return bool(lines) and all(
        solution.status == CONFLICT
        for solution in solve_all([requirement_text(line) for line in lines], environments, deadline=deadline))


def _pins_before(dependency_file, environments, deadline):
    """요청 전 조합의 (패키지, 버전). 조합을 찾지 못하면 파일에 직접 고정한 버전만 안다."""
    try:
        lines = usable_lines(as_file_set(dependency_file).parse()) if dependency_file else []
    except RequirementsFileError:
        lines = []
    if not lines:
        return set()
    pins = {(line.normalized_name, line.pinned_version) for line in lines if line.pinned_version}
    for solution in solve_all([requirement_text(line) for line in lines], environments, deadline=deadline):
        pins.update(solution.pins.items())
    return pins


def _resolved_version(name, solutions):
    """모든 팀 환경의 조합에 똑같이 들어간 버전. 하나로 확인하지 못했으면 빈 문자열."""
    versions = {solution.pins.get(name, '') for solution in solutions if solution.status == RESOLVED}
    return versions.pop() if len(versions) == 1 and all(s.status == RESOLVED for s in solutions) else ''


def evaluate_request(project, dependency_file, requirement):
    """패키지 추가 요청의 판정 JSON(dict). DB에 저장하지 않는다.

    dependency_file은 파일 하나나 묶음(FileSet)이고, 프로젝트에 아직 파일이 없으면 None이다. 같은 패키지가 이미 있으면 요청한 조건으로
    바꾼 조합을 판정한다. requirement를 해석할 수 없으면 ValidationError(400)를 낸다.
    요청 전 조합에도 있던 취약점은 판정에 넣지 않고 existing_reasons에 담는다.
    """
    _check_file(project, dependency_file)
    line, reasons, existing_reasons = _parse_request(requirement), [], []
    name = line.normalized_name
    deadline = time.monotonic() + REQUEST_SECONDS

    def add(code, package, message, evidence_ids=()):
        reasons.append({
            'code': code, 'package': package, 'message': message, 'evidence_ids': list(evidence_ids)})

    environments, version, pins = project_environments(project), line.pinned_version, set()
    resolved_version = ''
    statuses = [UNKNOWN] * len(environments)
    try:
        found = fetch_project(name, deadline)
    except ExternalAPIError:
        found = None
        exists = True  # 확인하지 못했을 뿐이므로 없는 패키지로 단정하지 않는다
        add('LOOKUP_FAILED', name, 'PyPI 조회에 실패해 패키지 정보를 확인하지 못했습니다.')
    else:
        allowed = SpecifierSet(line.specifier)
        exists = found is not None and any(
            parse_version(raw) and allowed.contains(raw, prereleases=True) for raw in found.releases)
        if not exists:
            add('NOT_FOUND', name, 'PyPI에 패키지가 없습니다.' if found is None else 'PyPI에 조건에 맞는 버전이 없습니다.')
        elif not version:
            version = found.latest_version

    if exists:
        others, skipped = existing_lines(dependency_file, name)
        solutions = solve_all(
            [requirement_text(item) for item in [*others, line]], environments, deadline=deadline)
        statuses = [solution.status for solution in solutions]
        resolved_version = _resolved_version(name, solutions)
        pins = {pin for solution in solutions for pin in solution.pins.items()}
        version = next((s.pins[name] for s in solutions if name in s.pins), version)
        if CONFLICT in statuses:
            conflicting = [env for env, status in zip(environments, statuses) if status == CONFLICT]
            add('CONFLICT', name, (
                '요청하기 전부터 의존성 파일의 패키지들이 같이 설치되지 않습니다. 파일의 버전을 먼저 고친 뒤 다시 요청하세요.'
                if _conflicts_before(dependency_file, conflicting, deadline)
                else '일부 또는 모든 팀 환경에서 같이 설치되는 버전 조합이 없습니다.'))
        errors = {solution.error_code for solution in solutions if solution.status == UNKNOWN}
        if 'no_wheel' in errors:
            add('NO_WHEEL', name, '설치용 wheel이 없는 패키지가 있어 조합을 계산할 수 없습니다.')
        if errors - {'no_wheel'}:
            add('LOOKUP_FAILED', name, '버전 조합을 계산하지 못했습니다.')
        if skipped:
            add('LOOKUP_FAILED', name, '기존 파일에 해석하지 못한 내용이 있어 전체 조합을 확인하지 못했습니다.')
        release = found.find(version) if found and version else None
        if release and release.released_at and (
            release.released_at > timezone.now() - timedelta(days=NEW_RELEASE_DAYS)
        ):
            add('TOO_NEW', name, f'{release.version} 버전은 배포된 지 {NEW_RELEASE_DAYS}일이 지나지 않았습니다.')

    # 조합이 없어도 요청한 패키지 자체의 권고는 확인한다.
    if version and not any(pin[0] == name for pin in pins):
        pins.add((name, version))
    source = Source(deadline)
    advisories = source.advisories(sorted({name} | {pin[0] for pin in pins}))
    affected, unclear = {}, {}
    if not exists and not version:
        affected[name] = {
            osv_id for osv_id, record in advisories[name].records.items()
            if osv_id.startswith('MAL-') and not (record and record.withdrawn)
        }
    for package, pinned in pins:
        matched, unknown = advisories[package].judge(pinned)
        affected.setdefault(package, set()).update(matched)
        unclear.setdefault(package, set()).update(unknown)
    existing = {}
    if any(ids for package, ids in affected.items() if package != name):
        for package, pinned in _pins_before(dependency_file, environments, deadline):
            if package != name and affected.get(package):
                existing.setdefault(package, set()).update(advisories[package].judge(pinned)[0])
    for package, ids in sorted(affected.items(), key=lambda pair: (pair[0] != name, pair[0])):
        malicious = sorted(osv_id for osv_id in ids if osv_id.startswith('MAL-'))
        if malicious:
            add('MALICIOUS', package, '악성 패키지 권고에 해당합니다.', malicious)
        before = (ids & existing.get(package, set())) - set(malicious)
        if before:
            existing_reasons.append({
                'code': 'VULNERABLE', 'package': package, 'message': '요청 전부터 있던 알려진 취약점입니다.',
                'evidence_ids': sorted(before)})
        if ids - set(malicious) - before:
            add('VULNERABLE', package, '이 버전을 넣으면 알려진 취약점이 있는 패키지가 설치됩니다.',
                sorted(ids - set(malicious) - before))
    for package, ids in sorted(unclear.items()):
        if ids:
            add('LOOKUP_FAILED', package, '이 버전에 해당하는지 판정하지 못한 취약점이 있습니다.', sorted(ids))
    if not all(item.complete for item in advisories.values()):
        times = [item.stored_checked_at for item in advisories.values() if item.stored_checked_at]
        add('LOOKUP_FAILED', name, '취약점 조회에 실패한 패키지가 있습니다.' + (
            f' {timezone.localtime(min(times)):%Y-%m-%d %H:%M}에 확인한 저장된 자료를 대신 썼습니다.' if times else ''))
    similar = similar_popular_name(name)
    if similar:
        add('SIMILAR_NAME', name, f'인기 패키지 {similar}와 이름이 비슷합니다. 오타가 아닌지 확인하세요.')

    order = list(VERDICTS)
    reasons.sort(key=lambda reason: order.index(reason['code']))
    results = {VERDICTS[reason['code']] for reason in reasons}
    verdict = next((v for v in ('block', 'review', 'unknown') if v in results), 'pass')
    return {
        'schema_version': 1,
        'requirement': requirement,
        'resolved_version': resolved_version,
        'verdict': verdict,
        'reasons': reasons,
        'existing_reasons': existing_reasons,
        'environments': [
            {'python_version': python_version, 'platform': platform, 'status': status}
            for (python_version, platform), status in zip(environments, statuses)
        ],
        # 통과한 요청에는 바꿀 이유가 없으므로 후보를 내지 않는다.
        'alternatives': [] if verdict == 'pass' else suggest(name, found),
        'checked_at': timezone.localtime().isoformat(timespec='seconds'),
    }
