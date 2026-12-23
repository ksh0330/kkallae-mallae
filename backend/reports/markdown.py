"""저장된 AnalysisRun을 Markdown 보고서로 바꾼다. DB를 수정하지 않는다.

조회 실패나 미확인을 '취약점 없음'으로 쓰지 않는다. 문구는 frontend/src/views/analysis/labels.js와 맞춘다.
"""

import re
from urllib.parse import quote

from django.utils import timezone

from analysis.serializers import AnalysisDetailSerializer

RUN_STATUS = {'completed': '분석 완료', 'partial': '일부 미확인', 'failed': '분석 실패', 'pending': '대기 중'}
SECURITY_STATUS = {
    'affected': '취약점 발견', 'unknown': '미확인', 'not_evaluated': '조회하지 않음',
    'no_known_vulnerabilities': '알려진 취약점 미발견',
}
PLAN_STATUS = {'resolved': '같이 설치 가능', 'conflict': '맞는 조합 없음', 'unknown': '확인하지 못함'}
STRATEGY = {'keep_major': '주 버전 유지', 'resolve_all': '취약점 최소화'}
PLATFORM = {'windows': 'Windows', 'macos': 'macOS', 'linux': 'Linux'}
SEVERITY = {'CRITICAL': '심각', 'HIGH': '높음', 'MODERATE': '보통', 'LOW': '낮음'}  # 심각한 순서
INPUT_REASON = {
    'version_not_pinned': '버전이 정해지지 않아 조회하지 않았습니다.',
    'unsupported': '설치 옵션, 인터넷 주소, 내 컴퓨터의 폴더로 적은 줄은 분석하지 않습니다.',
    'parse_error': '읽을 수 없는 줄입니다.',
}
ERROR_REASON = {
    'package_not_found': 'PyPI에 없는 패키지입니다.',
    'version_not_found': 'PyPI에 없는 버전입니다.',
    'pypi_check_failed': 'PyPI 조회에 실패했습니다.',
    'osv_timeout': '취약점 조회 시간이 초과되었습니다.',
    'osv_failed': '취약점 조회에 실패했습니다.',
}
RUN_ERROR = {
    'no_requirements': '파일에 분석할 패키지가 없습니다.',
    'too_many_lines': '100줄 이하의 파일만 분석할 수 있습니다.',
    'file_too_large': '100KB 이하의 파일만 분석할 수 있습니다.',
}
NOTICE = (
    '공개된 취약점 목록(OSV)과 비교한 결과입니다. 취약점을 찾지 못했다는 결과가 안전을 보증하지 않습니다. '
    '고친 버전과 변경 안은 후보이며 코드가 그대로 동작하는지는 테스트로 확인해야 합니다.'
)


def _text(value):
    """외부나 사용자가 쓴 글이 제목, 표, 링크, HTML로 해석되지 않게 한 줄로 만들고 기호를 막는다."""
    return re.sub(r'([\\`*_\[\]<>|#~&])', r'\\\1', ' '.join(str(value).split()))


def _table(headers, rows):
    lines = [headers, ['---'] * len(headers), *rows]
    return [f'| {" | ".join(cells)} |' for cells in lines]


def _osv_link(osv_id):
    return f'[{_text(osv_id)}](https://osv.dev/vulnerability/{quote(osv_id, safe="")})'


def _name(item):
    return _text(item['package_name'] or item['raw_line'])


def _version(item):
    return _text(item['pinned_version'] or item['specifier'] or '-')


def _groups(item):
    """같은 취약점의 GHSA·PYSEC 레코드를 하나로 묶고 심각한 순서로 정렬한다."""
    groups = {}
    for finding in item['findings']:
        groups.setdefault(finding['group_id'], []).append(finding)
    order = list(SEVERITY)

    def rank(records):
        return min(order.index(r['severity']) if r['severity'] in order else len(order) for r in records)

    return sorted(groups.values(), key=lambda records: (rank(records), records[0]['group_id']))


def _is_affected(records):
    return any(record['judgement'] == 'affected' for record in records)


def _count(item):
    groups = _groups(item)
    affected = sum(_is_affected(records) for records in groups)
    unclear = len(groups) - affected
    parts = [f'{affected}개'] if affected else []
    if unclear:
        parts.append(f'해당 여부 미확인 {unclear}개')
    elif item['query_status'] != 'success':
        parts.append('일부 미확인' if affected else '확인하지 못함')
    return ', '.join(parts) or '찾지 못함'


def _headline(run):
    if run['status'] == 'failed':
        return RUN_ERROR.get(run['error_code'], '파일을 분석하지 못했습니다.')
    summary = run['summary']
    total, affected = summary['items'], summary['affected']
    unconfirmed = summary['unknown'] + summary['not_evaluated']
    if not total:
        return '저장된 패키지별 결과가 없습니다.'
    if affected:
        first = f'패키지 {total}개 중 {affected}개에서 알려진 취약점을 찾았습니다.'
    elif unconfirmed == total:
        return f'패키지 {total}개는 확인하지 못했습니다.'
    else:
        first = f'확인한 패키지 {total - unconfirmed}개에서 알려진 취약점을 찾지 못했습니다.'
    return f'{first} {unconfirmed}개는 확인하지 못했습니다.' if unconfirmed else first


def _overview(run, analysed_at):
    environment = run['environment']
    platforms = [PLATFORM.get(name, _text(name)) for name in environment.get('platforms', [])]
    python = [f'Python {_text(environment["python_version"])}'] if environment.get('python_version') else []
    return [
        f'# 의존성 분석 보고서: {_text(run["project"]["name"])}', '',
        f'- 분석 번호: {run["id"]}',
        f'- 상태: {RUN_STATUS[run["status"]]}',
        f'- 분석 시각: {timezone.localtime(analysed_at):%Y-%m-%d %H:%M (%Z)}',
        f'- 분석 환경: {", ".join([*python, *platforms]) or "기록 없음"}', '',
        f'**{_headline(run)}**', '',
        f'> {NOTICE}', '',
    ]


def _items(items):
    lines = ['## 패키지별 결과', '', *_table(['패키지', '버전', '결과', '알려진 취약점'], [
        [_name(item), _version(item), SECURITY_STATUS[item['security_status']], _count(item)] for item in items
    ]), '']
    reasons = [
        (item, INPUT_REASON.get(item['input_status']) or ERROR_REASON.get(item['error_code'])) for item in items]
    notes = [f'- 파일 {item["line_number"]}번째 줄 {_name(item)}: {reason}' for item, reason in reasons if reason]
    return [*lines, '확인하지 못한 이유', '', *notes, ''] if notes else lines


def _vulnerability(records):
    severity = next((label for key, label in SEVERITY.items() if key in {r['severity'] for r in records}), None)
    summary = next((_text(r['summary']) for r in records if r['summary']), '요약이 제공되지 않은 취약점입니다.')
    fixed = dict.fromkeys(_text(version) for r in records for version in r['fixed_versions'])
    cves = dict.fromkeys(_text(alias) for r in records for alias in r['aliases'] if alias.startswith('CVE-'))
    return [
        f'- **{severity or "심각도 정보 없음"}** {summary}',
        *([] if _is_affected(records) else ['  - 이 버전이 해당하는지 확인하지 못했습니다.']),
        f'  - 고친 버전 후보: {", ".join(fixed)}' if fixed else '  - 등록된 고친 버전이 없습니다.',
        f'  - 근거: {", ".join([*(_osv_link(r["osv_id"]) for r in records), *cves])}',
    ]


def _vulnerabilities(items):
    found = [item for item in items if item['findings']]
    if not found:
        return []
    lines = ['## 취약점 상세', '']
    for item in found:
        lines += [f'### {_name(item)} {_version(item)}', '']
        for records in _groups(item):
            lines += _vulnerability(records)
        lines.append('')
    return lines


def _change_note(change):
    notes = [
        *(['주 버전이 바뀜'] if change['major'] else []),
        *([] if change['direct'] else ['파일에 없지만 같이 설치됨']),
    ]
    return ', '.join(notes) or '-'


def _remaining(entry):
    ids = ', '.join(_text(osv_id) for osv_id in entry['evidence_ids'])
    suffix = '' if entry['judgement'] == 'affected' else ' (해당 여부 미확인)'
    return f'- {_text(entry["package"])} {_text(entry["version"])}: {ids}{suffix}'


def _plan(plan):
    resolved = plan['status'] == 'resolved'
    lines = [f'### {STRATEGY[plan["strategy"]]}', '', f'결과: {PLAN_STATUS[plan["status"]]}', '']
    lines += [
        f'- {PLATFORM.get(env["platform"], _text(env["platform"]))}, Python {_text(env["python_version"])}: '
        f'{PLAN_STATUS[env["status"]]}' for env in plan['environments']
    ]
    lines.append('')
    if plan['changes']:
        lines += [*_table(['패키지', '현재', '변경 후보', '참고'], [
            [_text(c['package']), _text(c['from']), _text(c['to']), _change_note(c)] for c in plan['changes']
        ]), '']
    elif resolved:
        lines += ['바꿀 버전이 없습니다.', '']
    if plan['remaining']:
        lines += ['적용해도 남는 취약점 기록', '', *map(_remaining, plan['remaining']), '']
    if not resolved:
        lines += ['일부 또는 모든 환경에서 남은 취약점을 확인하지 못했습니다.', '']
    elif not plan['remaining']:
        lines += ['남은 취약점 기록이 없습니다.', '']
    return lines


def _plans(plans):
    if not plans:
        return []
    return [
        '## 버전 변경 두 가지 안', '',
        '팀이 쓰는 환경에서 같이 설치되는지 계산한 후보이며 실제로 설치해 보지는 않았습니다.', '',
        *(line for plan in plans for line in _plan(plan)),
    ]


def build_report(analysis_run):
    run = AnalysisDetailSerializer(analysis_run).data
    lines = _overview(run, analysis_run.completed_at or analysis_run.created_at)
    if run['items']:
        lines += _items(run['items'])
    lines += [*_vulnerabilities(run['items']), *_plans(run['plans'])]
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip() + '\n'
