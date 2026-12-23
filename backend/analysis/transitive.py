"""파일에 적지 않았지만 함께 설치되는 패키지(간접 의존성)의 취약점.

개수를 세는 기준은 '지금 설치하면 깔리는 모든 패키지'이다. 파일에 적은 패키지는 AnalysisItem과 unpinned에,
함께 설치되는 패키지는 여기에 담는다. 같은 패키지는 한 번, 같은 취약점의 GHSA·PYSEC 레코드는 하나로 센다.
"""

from vulnerabilities.grouping import group_ids
from vulnerabilities.judgement import fixed_versions
from vulnerabilities.models import PackageVulnerability, Vulnerability

from .lookup import NO_KNOWN
from .resolver import RESOLVED

AFFECTED = 'affected'
UNKNOWN = 'unknown'


def _finding(osv_id, record):
    return {
        'osv_id': osv_id,
        'severity': record.severity if record else '',
        'summary': record.summary if record else '',
        'aliases': record.aliases if record else [],
        'fixed_versions': fixed_versions(record.affected) if record else [],
    }


def check_transitive(lines, current, source):
    """[{package, version, security_status, evidence_ids, complete, aliases, findings}]

    적힌 그대로 계산한 조합(current)에서 파일에 없는 패키지를 지금 설치되는 버전으로 확인한다.
    취약점이 없는 패키지도 담는다. 지난 분석과 비교할 때 어느 버전이었는지 알아야 한다.
    조합이 성립하지 않는 환경에서는 무엇이 함께 설치되는지 알 수 없어 담지 않는다.
    """
    direct = {line.normalized_name for line in lines}
    pins = sorted({
        pin for solution in current if solution.status == RESOLVED
        for pin in solution.pins.items() if pin[0] not in direct
    })
    if not pins:
        return []
    advisories = source.advisories(sorted({name for name, _ in pins}))

    results = []
    for name, version in pins:
        affected, unclear = advisories[name].judge(version)
        complete = not unclear and advisories[name].complete
        findings = [_finding(osv_id, advisories[name].records.get(osv_id)) for osv_id in sorted(affected)]
        results.append({
            'package': name, 'version': version,
            'security_status': AFFECTED if affected else NO_KNOWN if complete else UNKNOWN,
            'evidence_ids': [finding['osv_id'] for finding in findings], 'complete': complete,
            'aliases': {finding['osv_id']: finding['aliases'] for finding in findings},
            'findings': findings,
        })
    return results


def _from_plans(run):
    """함께 설치되는 패키지를 따로 저장하기 전의 분석. 어느 안에서 버전을 바꾸지 않고 남긴 것이 현재 버전이다."""
    direct = {item.normalized_name for item in run.items.all()}
    found = {}
    for plan in run.plans or []:
        changed = {change['package'] for change in plan.get('changes') or []}
        for row in plan.get('remaining') or []:
            if row['judgement'] == AFFECTED and row['package'] not in direct and row['package'] not in changed:
                found.setdefault((row['package'], row['version']), set()).update(row['evidence_ids'])
    if not found:
        return []
    ids = {osv_id for values in found.values() for osv_id in values}
    records = {record.osv_id: record for record in Vulnerability.objects.filter(pk__in=ids).prefetch_related('aliases')}
    fixed = {
        (link.package.normalized_name, link.vulnerability_id): link.fixed_versions
        for link in PackageVulnerability.objects.filter(vulnerability_id__in=ids).select_related('package')
    }

    def finding(name, osv_id):
        record = records.get(osv_id)
        return {
            'osv_id': osv_id,
            'severity': record.severity if record else '',
            'summary': record.summary if record else '',
            'aliases': [alias.alias for alias in record.aliases.all()] if record else [],
            'fixed_versions': fixed.get((name, osv_id)) or [],
        }

    results = []
    for (name, version), values in sorted(found.items()):
        findings = [finding(name, osv_id) for osv_id in sorted(values)]
        results.append({
            'package': name, 'version': version, 'security_status': AFFECTED, 'evidence_ids': sorted(values),
            'complete': False, 'aliases': {entry['osv_id']: entry['aliases'] for entry in findings},
            'findings': findings,
        })
    return results


def transitive_rows(run):
    return _from_plans(run) if run.transitive is None else run.transitive


def finding_groups(entry):
    """{osv_id: 그룹 ID}"""
    return group_ids(
        [finding['osv_id'] for finding in entry['findings']],
        [(finding['osv_id'], alias) for finding in entry['findings'] for alias in finding['aliases']])
