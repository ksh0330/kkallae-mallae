"""패키지 목록 검색과 상세 화면에 쓰는 카탈로그 조회. 수집해 둔 데이터만 쓴다."""

from django.db.models import Case, Count, F, IntegerField, Q, Value, When, prefetch_related_objects
from packaging.utils import canonicalize_name

from config.search import filter_by_words, split_words
from vulnerabilities.catalog import NONE_KNOWN, catalog_links, version_status
from vulnerabilities.judgement import AFFECTED, UNKNOWN

from .models import Package, PackageVersion
from .purposes import described_in_korean, drop_generic, english_terms
from .serializers import DependencySerializer
from .versions import parse_version

RECENT_VERSIONS = 10
CLEAN_CANDIDATES = 100  # 취약점이 없는 버전은 높은 버전부터 이만큼만 찾는다


def packages_with_counts():
    return Package.objects.annotate(vulnerability_count=Count(
        'vulnerabilities__alias_group_id', distinct=True, filter=Q(vulnerabilities__withdrawn_at=None)))


def find_known(names):
    """{정규화 이름: 이름, 설명, 최신 버전}. 카탈로그에 없는 이름은 빠진다."""
    rows = Package.objects.filter(normalized_name__in={canonicalize_name(name) for name in names})
    return {
        row['normalized_name']: row
        for row in rows.values('name', 'normalized_name', 'summary', 'latest_version')
    }


def attach_known(items, known):
    """[{name, reason}]에서 카탈로그에 있는 것만 남기고 실제 이름과 설명을 붙인다. 겹치는 이름은 하나만 남긴다."""
    found = {}
    for item in items:
        name = canonicalize_name(item['name'])
        if name in known:
            found.setdefault(name, {**known[name], 'reason': item['reason']})
    return list(found.values())


def _conditions(word):
    name = canonicalize_name(word).strip('-') or word  # 기호뿐이면 적은 그대로 찾는다
    in_name = Q(normalized_name__contains=name)
    in_keywords, in_summary = Q(keywords__icontains=word), Q(summary__icontains=word)
    in_summary |= Q(normalized_name__in=described_in_korean(word))
    for term in english_terms(word):
        in_name |= Q(normalized_name__contains=canonicalize_name(term.replace(' ', '-')))
        in_keywords |= Q(keywords__icontains=term)
        in_summary |= Q(summary__icontains=term)
    return [(in_name, 3), (in_keywords, 2), (in_summary, 1)]


def search(text):
    """모든 단어가 이름, 키워드, 설명(한국어 한 줄 설명 포함) 중 어딘가에 있는 패키지.

    검색어 전체가 이름과 같은 것, 이름이 그 말로 시작하는 것, 이름에 있는 것이 먼저이고 그다음은 관련도, 다운로드 순위이다.
    """
    packages, words = packages_with_counts(), split_words(text)
    rank = F('download_rank').asc(nulls_last=True)
    if not words:
        return packages.order_by(rank, 'normalized_name')
    name = canonicalize_name('-'.join(words))
    match = Case(
        When(normalized_name=name, then=Value(0)), When(normalized_name__startswith=name, then=Value(1)),
        When(normalized_name__contains=name, then=Value(2)), default=Value(3), output_field=IntegerField())
    return filter_by_words(packages, drop_generic(words), _conditions).order_by(
        match, '-relevance', rank, 'normalized_name')


def _groups(links):
    return len({link.vulnerability.alias_group_id for link in links})


def _clean_version(package, releases, links):
    """알려진 취약점을 찾지 못한 가장 높은 정식 버전. 배포를 취소한 버전은 뺀다. 확인하지 못하면 빈 문자열."""
    usable = [(parsed, raw) for raw in releases if (parsed := parse_version(raw)) and not parsed.is_prerelease]
    for _, raw in sorted(usable, reverse=True)[:CLEAN_CANDIDATES]:
        if version_status(package, raw, links)[0] == NONE_KNOWN:
            return raw
    return ''


def _releases(packages):
    """{package_id: 설치할 수 있는 버전 목록}. 한 번의 조회로 가져온다."""
    releases = {package.pk: [] for package in packages}
    if releases:
        rows = PackageVersion.objects.filter(package__in=releases, yanked_status__in=[
            PackageVersion.YankedStatus.NONE, PackageVersion.YankedStatus.PARTIAL,
        ]).values_list('package_id', 'version')
        for package_id, version in rows:
            releases[package_id].append(version)
    return releases


def attach_latest_counts(packages):
    """목록의 패키지마다 최신 버전에 해당하는 취약점 수를 붙인다. 확인하지 못했으면 0이 아니라 None이다."""
    links = catalog_links(packages)
    affected = []
    for package in packages:
        status, current = version_status(package, package.latest_version, links[package.pk])
        package.latest_vulnerability_count = None if status == UNKNOWN else _groups(current)
        package.clean_version = ''
        if status == AFFECTED:
            affected.append(package)
    releases = _releases(affected)
    for package in affected:
        package.clean_version = _clean_version(package, releases[package.pk], links[package.pk])
    return packages


def describe(package):
    """최신 버전의 상태, 최근 버전별 취약점 수, 의존성, 취약점 목록."""
    links = catalog_links([package])[package.pk]
    prefetch_related_objects(links, 'vulnerability__aliases')
    status, current = version_status(package, package.latest_version, links)
    affecting = {link.pk for link in current}

    versions = []
    for release in package.versions.exclude(
        yanked_status=PackageVersion.YankedStatus.NO_FILES,
    ).order_by(F('released_at').desc(nulls_last=True), '-pk')[:RECENT_VERSIONS]:
        release_status, matched = version_status(package, release.version, links)
        versions.append({
            'version': release.version, 'released_at': release.released_at,
            'requires_python': release.requires_python, 'yanked_status': release.yanked_status,
            'is_prerelease': release.is_prerelease, 'security_status': release_status,
            'vulnerability_count': _groups(matched),
        })

    latest = package.versions.filter(version=package.latest_version).first()
    dependencies = latest.dependencies.exclude(is_extra=True).order_by('name') if latest else []
    order = ['CRITICAL', 'HIGH', 'MODERATE', 'LOW', '']
    links.sort(key=lambda link: (
        link.pk not in affecting, order.index(link.vulnerability.severity), link.vulnerability_id))
    return {
        'security_status': status,
        'latest_vulnerability_count': _groups(current) if status == AFFECTED else 0,
        'versions': versions,
        'clean_version': _clean_version(package, _releases([package])[package.pk], links) if status == AFFECTED else '',
        'dependency_status': latest.dependency_status if latest else PackageVersion.DependencyStatus.NOT_COLLECTED,
        'dependencies': DependencySerializer(dependencies, many=True).data,
        'vulnerabilities': [
            {
                'osv_id': link.vulnerability_id, 'group_id': link.vulnerability.alias_group_id,
                'record_type': link.vulnerability.record_type, 'severity': link.vulnerability.severity,
                'summary': link.vulnerability.summary,
                'aliases': sorted(item.alias for item in link.vulnerability.aliases.all()),
                'fixed_versions': link.fixed_versions, 'published_at': link.vulnerability.published_at,
                'affects_latest': link.pk in affecting,
            }
            for link in links
        ],
    }
