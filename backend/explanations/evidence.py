"""DB에 저장된 판정에서 AI에 보낼 정형 값만 고른다.

사용자, 프로젝트 이름, 파일 원문, 입력 원문, 요청 목적은 넣지 않는다. 외부 설명문(취약점 요약 등)은 근거에 넣지 않고,
vulnerability_notes.py가 길이를 잘라 풀어 쓸 자료로만 따로 보낸다.
"""

from collections import Counter

from analysis.recommendation import recommend_plan
from analysis.serializers import run_groups
from analysis.transitive import transitive_rows
from analysis.services import existing_lines
from projects.files import current_file_set
from vulnerabilities.grouping import count_vulnerabilities

from .old_recommendation import recommend_plan_v4

MAX_IDS = 5
MAX_ROWS = 20


class _Now:
    """취약점을 화면과 같은 방식으로 센다. 여러 곳에 등록된 같은 취약점은 1개이다."""

    def __init__(self, groups=None):
        self.groups = groups or {}

    def ids(self, package, values):
        values = sorted(values or [])
        return {'vulnerability_count': count_vulnerabilities(values, self.groups.get(package)), 'evidence_ids': values[:MAX_IDS]}

    def severities(self, findings):
        return {}  # 기록마다 매긴 등급이라 취약점 수와 맞지 않는다.

    def recommend(self, plans):
        chosen = recommend_plan(plans, self.groups)
        return chosen and {key: value for key, value in chosen.items() if not key.endswith('_records')}


class _Version4:
    """프롬프트 4가 쓰던 근거. 그때 저장한 설명을 찾는 데만 쓴다."""

    def ids(self, package, values):
        values = sorted(values or [])
        return {'evidence_id_count': len(values), 'evidence_ids': values[:MAX_IDS]}

    def severities(self, findings):
        return {'severities': dict(sorted(Counter(finding.severity or 'unknown' for finding in findings).items()))}

    def recommend(self, plans):
        return recommend_plan_v4(plans)


def _rows(rows):
    return {'count': len(rows), 'shown': rows[:MAX_ROWS]}


def _environments(rows):
    return [{key: row.get(key) for key in ('python_version', 'platform', 'status')} for row in rows or []]


def _reasons(rows, style):
    return _rows([
        {'code': reason.get('code'), 'package': reason.get('package'),
         **style.ids(reason.get('package'), reason.get('evidence_ids'))}
        for reason in rows or []
    ])


def package_request_evidence(package_request, *, old=False):
    style = _Version4() if old else _Now()
    detail = package_request.verdict_detail
    names = [item.get('package') for item in detail.get('alternatives') or []][:MAX_IDS]
    # 판정한 뒤에 파일이 바뀔 수 있으므로 지금의 최신 파일로 확인한다.
    lines, _ = existing_lines(current_file_set(package_request.project), '') if names else ([], False)
    installed = {line.normalized_name for line in lines}
    in_use = [name for name in names if name in installed]
    return {
        'type': 'package_request',
        'requirement': package_request.requirement,
        'verdict': package_request.verdict,
        'reasons': _reasons(detail.get('reasons'), style),
        'existing_reasons': _reasons(detail.get('existing_reasons'), style),
        'environments': _environments(detail.get('environments')),
        'alternatives': [name for name in names if name not in installed],
        **({'alternatives_in_use': in_use} if in_use else {}),
    }


def _item(item, style):
    findings = list(item.findings.all())
    return {
        'package': item.normalized_name,
        'version': item.pinned_version,
        'input_status': item.input_status,
        'query_status': item.query_status,
        'security_status': item.security_status,
        **style.severities(findings),
        **style.ids(item.normalized_name, [finding.vulnerability_id for finding in findings]),
    }


def _plan(plan, style):
    return {
        'strategy': plan.get('strategy'),
        'status': plan.get('status'),
        'changes': _rows([
            # environments는 환경마다 버전이 다를 때만 있다.
            {key: change.get(key) for key in ('package', 'from', 'to', 'direct', 'major', 'environments')
             if key != 'environments' or key in change}
            for change in plan.get('changes') or []
        ]),
        'remaining': _rows([
            {**{key: row.get(key) for key in ('package', 'version', 'judgement')}, **style.ids(row.get('package'), row.get('evidence_ids'))}
            for row in plan.get('remaining') or []
        ]),
        'environments': _environments(plan.get('environments')),
    }


def _unpinned(entry, style):
    """버전을 고정하지 않은 줄을 지금 설치되는 버전으로 확인한 결과."""
    return {
        **{key: entry.get(key) for key in ('package', 'version', 'security_status')},
        **style.ids(entry.get('package'), entry.get('evidence_ids')),
    }


def analysis_evidence(run, *, old=False):
    style = _Version4() if old else _Now(run_groups(run))
    # 버전을 고정하지 않은 줄은 항목에는 '평가 안 함'이므로, 설치 예정 버전의 결과로 바꿔 보낸다.
    installed = {entry['line_number'] for entry in run.unpinned}
    items = [item for item in run.items.prefetch_related('findings') if item.line_number not in installed]
    # 취약점이 있거나 확인하지 못한 줄만 보내고 나머지는 개수로 알린다.
    notable = [item for item in items if item.security_status != 'no_known_vulnerabilities']
    notable.sort(key=lambda item: (item.security_status != 'affected', item.line_number))
    evidence = {
        'type': 'analysis',
        'status': run.status,
        'error_code': run.error_code,
        'environment': {key: run.environment.get(key) for key in ('python_version', 'platforms')},
        'security_status_counts': dict(sorted(Counter(item.security_status for item in items).items())),
        'items': _rows([_item(item, style) for item in notable]),
        'unpinned': _rows(sorted(
            [_unpinned(entry, style) for entry in run.unpinned], key=lambda entry: entry['security_status'] != 'affected')),
        'plans': [_plan(plan, style) for plan in run.plans or []],
        'recommendation': style.recommend(run.plans or []),
    }
    if old:
        return evidence
    # 있을 때만 넣는다. 없는 분석은 저장해 둔 설명을 그대로 쓴다.
    transitive = [
        {
            **{key: entry[key] for key in ('package', 'version', 'security_status')},
            **style.ids(entry['package'], entry['evidence_ids']),
            'has_fixed_version': any(finding['fixed_versions'] for finding in entry['findings']),
        }
        for entry in transitive_rows(run) if entry['security_status'] != 'no_known_vulnerabilities'
    ]
    if transitive:
        evidence['transitive'] = _rows(sorted(transitive, key=lambda entry: entry['security_status'] != 'affected'))
    return evidence
