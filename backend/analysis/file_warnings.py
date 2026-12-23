"""의존성 파일을 팀 기준으로 내보낼 때 알릴 경고. 저장하지 않고 조회할 때 만든다.

파일이 바뀌면 분석도 새로 해야 하지만, 그대로 남은 줄에서 지난 분석이 찾은 문제는 사라진 것이 아니므로 이어서 알린다.
"""

import time
from dataclasses import dataclass

from packages.external import ExternalAPIError, fetch_all
from packages.pypi import fetch_project

from .environment import latest_run
from .models import AnalysisItem, AnalysisRun
from .requirements_parser import VALID, RequirementsFileError

LOOKUP_SECONDS = 5
RECENT_RUNS = 10  # 지난 결과를 찾아볼 분석 수
MISSING = ('package_not_found', 'version_not_found')
_ORDER = ['affected', 'unknown', 'not_evaluated', 'no_known_vulnerabilities']


@dataclass(frozen=True)
class LineResult:
    security_status: str
    error_code: str = ''
    version: str = ''
    evidence_ids: tuple = ()


def _done(runs):
    return runs.filter(status__in=[AnalysisRun.Status.COMPLETED, AnalysisRun.Status.PARTIAL])


def _key(row):
    return row.normalized_name, row.specifier, row.environment_marker


def _line_results(run):
    """[(AnalysisItem, LineResult)]. 버전을 지정하지 않은 줄은 분석할 때 설치되던 버전의 결과이다."""
    installed = {}
    # 환경마다 버전이 다르면 한 줄에 결과가 여러 개이다. 가장 나쁜 결과를 남긴다.
    for entry in sorted(run.unpinned, key=lambda entry: _ORDER.index(entry['security_status']), reverse=True):
        installed[entry['line_number']] = LineResult(
            entry['security_status'], version=entry.get('version', ''),
            evidence_ids=tuple(entry.get('evidence_ids', [])))
    return [
        (item, installed.get(item.line_number) or LineResult(
            item.security_status, item.error_code, item.pinned_version,
            tuple(sorted(f.vulnerability_id for f in item.findings.all() if f.judgement == 'affected'))))
        for item in run.items.prefetch_related('findings')
    ]


def current_results(files):
    """이 묶음을 마지막으로 분석한 결과 {줄 번호: LineResult}. 분석한 적이 없으면 None."""
    run = latest_run(files)
    return None if run is None else {item.line_number: result for item, result in _line_results(run)}


def carried_results(files, lines):
    """아직 분석하지 않은 파일에서, 내용이 같은 줄의 가장 최근 결과 {줄 번호: LineResult}. 문제가 있던 줄만 담는다."""
    past = {}
    for run in _done(files.primary.project.analysis_runs)[:RECENT_RUNS]:
        for item, result in _line_results(run):
            if item.normalized_name:
                past.setdefault(_key(item), result)
    found = {line.line_number: past.get(_key(line)) for line in lines if line.normalized_name}
    return {
        number: result for number, result in found.items()
        if result and (result.security_status == 'affected' or result.error_code in MISSING)}


def _find_missing(lines):
    """PyPI에 없는 고정 버전 {줄 번호: LineResult}. 조회하지 못한 것은 없는 버전이라고 하지 않는다."""
    deadline = time.monotonic() + LOOKUP_SECONDS
    projects = fetch_all(lambda name: fetch_project(name, deadline), [line.normalized_name for line in lines])
    missing = {}
    for line in lines:
        project = projects[line.normalized_name]
        if isinstance(project, ExternalAPIError) or (project and project.find(line.pinned_version)):
            continue
        code = 'version_not_found' if project else 'package_not_found'
        missing[line.line_number] = LineResult('unknown', code, line.pinned_version)
    return missing


def check_file(files):
    """(이 파일 묶음을 분석했는지, {줄 번호: LineResult}). 분석하지 않았으면 문제가 있는 줄만 담는다."""
    current = current_results(files)
    if current is not None:
        return True, current
    try:
        lines = files.parse()
    except RequirementsFileError:
        return False, {}
    results = carried_results(files, lines)
    unchecked = [line for line in lines if line.input_status == VALID and line.line_number not in results]
    return False, {**_find_missing(unchecked), **results}


def build_warnings(files, is_analysed, results, *, is_environment_changed=False):
    """[{code, line_number, file, package, version, message, evidence_ids}]. line_number는 그 파일의 줄 번호이고, 파일 전체의 경고는 line_number가 null이다."""
    warnings = []

    def add(code, message, line=None, result=None):
        file, number = files.source_of(line.line_number) if line else (None, None)
        warnings.append({
            'code': code, 'line_number': number, 'file': file.display_name if file else '', 'package': line.normalized_name if line else '',
            'version': result.version if result else '', 'message': message,
            'evidence_ids': list(result.evidence_ids) if result else []})

    if not is_analysed:
        add('NOT_ANALYSED', '지금 의존성 파일은 아직 분석하지 않았습니다. 분석해야 취약점이 있는지 알 수 있습니다.')
    elif is_environment_changed:
        add('ENVIRONMENT_CHANGED', '분석한 뒤에 Python 버전이나 운영체제가 변경되었습니다. 다시 분석해야 지금 환경의 결과를 알 수 있습니다.')
    try:
        lines = [line for line in files.parse() if line.normalized_name]
    except RequirementsFileError:
        lines = []
    when = '' if is_analysed else '지난 분석에서 '
    for line in lines:
        result = results.get(line.line_number)
        if result is None:
            continue
        name = f'{line.package_name} {result.version}'.strip()
        if result.error_code in MISSING:
            what = '패키지' if result.error_code == 'package_not_found' else '버전'
            add('NOT_FOUND', f'{name}: PyPI에 없는 {what}입니다.', line, result)
        if result.security_status == 'affected':
            add('VULNERABLE', f'{name}: {when}알려진 취약점을 찾았고, 파일의 버전이 그대로입니다.', line, result)
        elif is_analysed and result.error_code not in MISSING and (
            result.security_status in (AnalysisItem.SecurityStatus.UNKNOWN, AnalysisItem.SecurityStatus.NOT_EVALUATED)
        ):
            add('UNCONFIRMED', f'{name}: 취약점이 있는지 확인하지 못했습니다.', line, result)
    return warnings
