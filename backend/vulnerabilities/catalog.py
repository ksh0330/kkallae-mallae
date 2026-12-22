"""수집해 둔 OSV 레코드로 카탈로그 버전의 상태를 판정한다. 외부 API를 부르지 않는다."""

from packages.models import Package

from .judgement import AFFECTED, UNKNOWN, judge
from .models import PackageVulnerability

NONE_KNOWN = Package.OsvStatus.NONE_KNOWN.value


def catalog_links(packages):
    """{package_id: 철회되지 않은 연결 목록}"""
    links = {package.pk: [] for package in packages}
    for link in PackageVulnerability.objects.filter(
        package__in=links, vulnerability__withdrawn_at=None,
    ).select_related('vulnerability'):
        links[link.package_id].append(link)
    return links


def version_status(package, version, links):
    """(상태, 해당하는 연결 목록). 조회하지 못한 패키지는 unknown이며 취약점 없음으로 보지 않는다."""
    results = [(judge(link.affected, version).status, link) for link in links]
    affected = [link for status, link in results if status == AFFECTED]
    if affected:
        return AFFECTED, affected
    collected = package.osv_status in (Package.OsvStatus.FOUND, Package.OsvStatus.NONE_KNOWN)
    if not version or not collected or any(status == UNKNOWN for status, _ in results):
        return UNKNOWN, []
    return NONE_KNOWN, []
