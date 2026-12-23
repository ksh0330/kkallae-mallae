"""aliases로 이어진 OSV 레코드를 같은 취약점 그룹으로 묶는다."""

from collections import defaultdict

from .models import Vulnerability, VulnerabilityAlias


def group_ids(records, aliases):
    """{osv_id: 그룹 ID}. 그룹 ID는 구성원 중 가장 앞선 osv_id이다.

    records에 없는 별칭(CVE 등)도 레코드 사이를 잇는 데 사용한다.
    """
    parent = {}

    def find(node):
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for osv_id, alias in aliases:
        parent[find(osv_id)] = find(alias)
    members = defaultdict(list)
    for osv_id in records:
        members[find(osv_id)].append(osv_id)
    return {osv_id: min(ids) for ids in members.values() for osv_id in ids}


def count_vulnerabilities(osv_ids, groups=None):
    """osv_id 목록을 취약점 수로 센다. GHSA와 PYSEC에 따로 올라온 같은 취약점은 1개이다.

    화면(frontend의 labels.js countAdvisories)과 같은 방식이어야 숫자가 서로 맞는다. 그룹을 모두 알면 그룹 수이고,
    ID만 알면 PYSEC와 나머지가 서로 같은 취약점이라고 보고 많은 쪽을 센다.
    """
    ids = set(osv_ids)
    if groups and all(osv_id in groups for osv_id in ids):
        return len({groups[osv_id] for osv_id in ids})
    pysec = sum(osv_id.startswith('PYSEC-') for osv_id in ids)
    return max(pysec, len(ids) - pysec)


def current_groups():
    return group_ids(
        Vulnerability.objects.values_list('osv_id', flat=True),
        VulnerabilityAlias.objects.values_list('vulnerability_id', 'alias'),
    )


def regroup():
    """별칭이 변경된 뒤 호출한다. 값이 달라진 레코드만 갱신하고 그 수를 돌려준다."""
    groups = current_groups()
    changed = [
        record for record in Vulnerability.objects.only('osv_id', 'alias_group_id')
        if record.alias_group_id != groups[record.osv_id]
    ]
    for record in changed:
        record.alias_group_id = groups[record.osv_id]
    Vulnerability.objects.bulk_update(changed, ['alias_group_id'], batch_size=500)
    return len(changed)
