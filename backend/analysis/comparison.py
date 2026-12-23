"""이전 분석과 비교해 알려진 취약점이 새로 생겼는지, 해결됐는지, 남았는지 나눈다. 저장하지 않고 조회할 때 계산한다.

한쪽에서 확인하지 못한 패키지는 '해결'이나 '새로 생김'으로 단정하지 않고 unconfirmed에 담는다.
파일에 적은 패키지만 비교하며, 간접 의존성은 비교하지 않는다.
"""

from vulnerabilities.grouping import group_ids

from .models import AnalysisItem, AnalysisRun
from .transitive import transitive_rows


def _packages(run):
    """({패키지: {confirmed, versions, findings{osv_id: (aliases, severity)}}}, 읽지 못한 줄이 있는지)"""
    packages, unread = {}, False

    def state(name):
        return packages.setdefault(name, {'confirmed': True, 'versions': [], 'findings': {}})

    unpinned = {}
    for entry in run.unpinned:
        unpinned.setdefault(entry['line_number'], []).append(entry)

    for item in run.items.all():
        if not item.normalized_name:
            unread = True
            continue
        package = state(item.normalized_name)
        if item.input_status == AnalysisItem.InputStatus.VALID:
            package['versions'].append(item.pinned_version)
            package['confirmed'] &= item.query_status == AnalysisItem.QueryStatus.SUCCESS
            for finding in item.findings.all():
                if finding.judgement != 'affected':
                    package['confirmed'] = False
                    continue
                package['findings'][finding.vulnerability_id] = (finding.evidence.get('aliases', []), finding.severity)
        elif item.line_number in unpinned:
            for entry in unpinned[item.line_number]:
                if entry['version']:
                    package['versions'].append(entry['version'])
                package['confirmed'] &= entry['security_status'] != 'unknown' and entry.get('complete', False)
                for osv_id in entry['evidence_ids']:
                    package['findings'].setdefault(osv_id, (entry.get('aliases', {}).get(osv_id, []), ''))
        else:
            package['confirmed'] = False

    direct = set(packages)
    for entry in transitive_rows(run):
        if entry['package'] in direct:
            continue
        package = state(entry['package'])
        package['transitive'] = True
        package['versions'].append(entry['version'])
        package['confirmed'] &= entry['complete']
        severities = {finding['osv_id']: finding['severity'] for finding in entry['findings']}
        for osv_id in entry['evidence_ids']:
            package['findings'].setdefault(osv_id, (entry['aliases'].get(osv_id, []), severities.get(osv_id, '')))
    return packages, unread


def compare(run):
    """비교할 이전 분석이 없거나 이번 분석이 실패했으면 None."""
    if run.previous_run_id is None or run.status == AnalysisRun.Status.FAILED:
        return None
    previous = AnalysisRun.objects.prefetch_related('items__findings').get(pk=run.previous_run_id)
    (before, _), (after, unread) = _packages(previous), _packages(run)

    records = [
        (osv_id, aliases) for packages in (before, after)
        for package in packages.values() for osv_id, (aliases, _severity) in package['findings'].items()
    ]
    groups = group_ids(
        [osv_id for osv_id, _ in records], [(osv_id, alias) for osv_id, aliases in records for alias in aliases])

    def grouped(package):
        result = {}
        for osv_id, (_, severity) in (package or {}).get('findings', {}).items():
            result.setdefault(groups[osv_id], {})[osv_id] = severity
        return result

    # 조합이 성립하지 않거나 따로 저장하기 전의 분석은 같이 설치되는 패키지를 다 알지 못한다.
    partly = bool(run.conflicts) or run.transitive is None
    result = {'new': [], 'resolved': [], 'remaining': [], 'unconfirmed': []}
    for name in sorted({*before, *after}):
        old, new = before.get(name), after.get(name)
        old_groups, new_groups = grouped(old), grouped(new)
        for group in sorted({*old_groups, *new_groups}):
            found = {**old_groups.get(group, {}), **new_groups.get(group, {})}
            if group in old_groups and group in new_groups:
                kind = 'remaining'
            elif group in new_groups:
                kind = 'new' if old is None or old['confirmed'] else 'unconfirmed'
            elif new is None:
                kind = 'unconfirmed' if unread or (partly and old.get('transitive')) else 'resolved'
            else:
                kind = 'resolved' if new['confirmed'] else 'unconfirmed'
            result[kind].append({
                'package': name,
                'previous_version': ', '.join(dict.fromkeys((old or {}).get('versions', []))),
                'version': ', '.join(dict.fromkeys((new or {}).get('versions', []))),
                'osv_ids': sorted(found),
                'severity': next((value for value in found.values() if value), ''),
                'removed': new is None,
                'transitive': bool((new or old).get('transitive')),
            })
    return {'run_id': previous.pk, 'created_at': previous.created_at, **result}
