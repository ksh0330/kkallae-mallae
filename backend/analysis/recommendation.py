"""두 가지 안 중 하나를 규칙으로 고른다. AI를 쓰지 않으며 저장하지 않는다.

남는 취약점이 적은 안, 같으면 판정하지 못한 취약점, 주 버전 변경, 바꾸는 패키지가 적은 안의 순서로 고른다.
취약점은 화면과 같은 방식으로 세어, 여러 곳에 등록된 같은 취약점은 1개이다. 결정은 사용자가 한다.
"""

from vulnerabilities.grouping import count_vulnerabilities

from .resolver import KEEP_MAJOR, RESOLVE_ALL, RESOLVED

TITLES = {KEEP_MAJOR: '주 버전 유지', RESOLVE_ALL: '취약점 최소화'}


def _remaining_ids(plan, judgement):
    """{패키지: osv_id 집합}. 환경마다 나뉜 같은 기록을 두 번 세지 않는다."""
    found = {}
    for entry in plan['remaining']:
        if entry['judgement'] == judgement:
            found.setdefault(entry['package'], set()).update(entry['evidence_ids'])
    return found


def count_remaining(plan, judgement, groups=None):
    """안을 적용한 조합에 남는 취약점 수. groups는 분석 항목에서 아는 {패키지: {osv_id: 그룹 ID}}이다."""
    return sum(
        count_vulnerabilities(ids, (groups or {}).get(package))
        for package, ids in _remaining_ids(plan, judgement).items())


def _measure(plan, groups):
    return {
        'remaining_vulnerabilities': count_remaining(plan, 'affected', groups),
        'unclear_vulnerabilities': count_remaining(plan, 'unknown', groups),
        'major_changes': len({change['package'] for change in plan['changes'] if change['major']}),
        'changes': len({change['package'] for change in plan['changes']}),
    }


def recommend_plan(plans, groups=None):
    """{strategy, title, remaining_vulnerabilities, unclear_vulnerabilities, major_changes, changes,
    remaining_records, unclear_records, reasons[]}

    *_records는 같은 취약점을 하나로 묶지 않은 OSV 기록 수이고 안을 고를 때 쓰지 않는다. 조합을 확인한 안이 없거나, 고른 안에 바꿀 버전이 없으면 None.
    """
    measured = {plan['strategy']: _measure(plan, groups) for plan in plans if plan['status'] == RESOLVED}
    if not measured:
        return None
    strategy = min(measured, key=lambda key: (*measured[key].values(), key != KEEP_MAJOR))
    chosen = measured[strategy]
    if not chosen['changes']:
        return None

    other = next((key for key in measured if key != strategy), None)
    reasons = []
    if other is None:
        reasons.append('다른 안은 함께 설치되는 조합을 확인하지 못했습니다.')
    elif measured[other]['remaining_vulnerabilities'] != chosen['remaining_vulnerabilities']:
        reasons.append(
            f'남는 취약점이 {chosen["remaining_vulnerabilities"]}개로, '
            f'{TITLES[other]} 안의 {measured[other]["remaining_vulnerabilities"]}개보다 적습니다.')
    elif measured[other]['unclear_vulnerabilities'] != chosen['unclear_vulnerabilities']:
        reasons.append(
            f'두 안에 남는 취약점 수가 같고, 해당하는지 판정하지 못한 취약점은 {chosen["unclear_vulnerabilities"]}개로 '
            f'{TITLES[other]} 안의 {measured[other]["unclear_vulnerabilities"]}개보다 적습니다.')
    elif measured[other] != chosen:
        less = '주 버전이 변경되는' if measured[other]['major_changes'] != chosen['major_changes'] else '변경하는'
        reasons.append(f'두 안에 남는 취약점 수가 같아, {less} 패키지가 적은 쪽을 골랐습니다.')
    else:
        reasons.append('두 안에 남는 취약점 수와 바꾸는 패키지 수가 같습니다.')
    reasons.append(
        f'패키지 {chosen["major_changes"]}개는 주 버전이 변경되어 코드를 고쳐야 할 수 있습니다.' if chosen['major_changes']
        else '주 버전이 변경되는 패키지가 없습니다.')
    if chosen['unclear_vulnerabilities']:
        reasons.append(f'해당하는지 판정하지 못한 취약점이 {chosen["unclear_vulnerabilities"]}개 있습니다.')
    plan = next(plan for plan in plans if plan['strategy'] == strategy)
    records = {
        name: sum(map(len, _remaining_ids(plan, judgement).values()))
        for name, judgement in (('remaining_records', 'affected'), ('unclear_records', 'unknown'))}
    return {'strategy': strategy, 'title': TITLES[strategy], **chosen, **records, 'reasons': reasons}
