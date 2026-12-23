"""두 가지 안 중 하나를 규칙으로 고른다. AI를 쓰지 않으며 저장하지 않는다.

남는 취약점 기록이 적은 안, 같으면 판정하지 못한 기록, 주 버전 변경, 바꾸는 패키지가 적은 안의 순서로 고른다.
결정은 사용자가 한다.
"""

from .resolver import KEEP_MAJOR, RESOLVE_ALL, RESOLVED

TITLES = {KEEP_MAJOR: '주 버전 유지', RESOLVE_ALL: '취약점 최소화'}


def _measure(plan):
    def records(judgement):
        # 환경마다 나뉜 같은 기록을 두 번 세지 않는다.
        return len({
            (entry['package'], osv_id) for entry in plan['remaining'] if entry['judgement'] == judgement
            for osv_id in entry['evidence_ids']
        })

    return {
        'remaining_records': records('affected'), 'unclear_records': records('unknown'),
        'major_changes': len({change['package'] for change in plan['changes'] if change['major']}),
        'changes': len({change['package'] for change in plan['changes']}),
    }


def recommend_plan(plans):
    """{strategy, title, remaining_records, unclear_records, major_changes, changes, reasons[]}

    조합을 확인한 안이 없거나, 고른 안에 바꿀 버전이 없으면 None.
    """
    measured = {plan['strategy']: _measure(plan) for plan in plans if plan['status'] == RESOLVED}
    if not measured:
        return None
    strategy = min(measured, key=lambda key: (*measured[key].values(), key != KEEP_MAJOR))
    chosen = measured[strategy]
    if not chosen['changes']:
        return None

    other = next((key for key in measured if key != strategy), None)
    reasons = []
    if other is None:
        reasons.append('다른 안은 같이 설치되는 조합을 확인하지 못했습니다.')
    elif measured[other]['remaining_records'] != chosen['remaining_records']:
        reasons.append(
            f'남는 취약점 기록이 {chosen["remaining_records"]}건으로, '
            f'{TITLES[other]} 안의 {measured[other]["remaining_records"]}건보다 적습니다.')
    elif measured[other]['unclear_records'] != chosen['unclear_records']:
        reasons.append(
            f'두 안에 남는 취약점 기록 수가 같고, 판정하지 못한 기록은 {chosen["unclear_records"]}건으로 '
            f'{TITLES[other]} 안의 {measured[other]["unclear_records"]}건보다 적습니다.')
    elif measured[other] != chosen:
        less = '주 버전이 바뀌는' if measured[other]['major_changes'] != chosen['major_changes'] else '바꾸는'
        reasons.append(f'두 안에 남는 취약점 기록 수가 같아, {less} 패키지가 적은 쪽을 골랐습니다.')
    else:
        reasons.append('두 안에 남는 취약점 기록 수와 바꾸는 패키지 수가 같습니다.')
    reasons.append(
        f'패키지 {chosen["major_changes"]}개는 주 버전이 바뀌어 코드를 고쳐야 할 수 있습니다.' if chosen['major_changes']
        else '주 버전이 바뀌는 패키지가 없습니다.')
    if chosen['unclear_records']:
        reasons.append(f'해당하는지 판정하지 못한 기록이 {chosen["unclear_records"]}건 있습니다.')
    return {'strategy': strategy, 'title': TITLES[strategy], **chosen, 'reasons': reasons}
