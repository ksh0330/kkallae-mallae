"""data/processed/*.json을 카탈로그 테이블에 비파괴적으로 적재한다.

- 기존 행을 지우고 다시 만들지 않는다. 자연 키 기준으로 추가하거나 갱신한다.
- 이미 저장된 값보다 오래된 자료(collected_at / modified_at)는 무시한다.
- 전체를 하나의 트랜잭션으로 처리하므로 실패하면 아무것도 바뀌지 않는다.
"""

import json

from django.db import models, transaction
from django.utils.dateparse import parse_datetime
from packaging.utils import canonicalize_name

from packages.models import Package, PackageDependency, PackageVersion
from packages.versions import normalize_version

from .grouping import current_groups, regroup
from .judgement import fixed_versions
from .models import PackageVulnerability, Vulnerability, VulnerabilityAlias

FILES = (
    'packages', 'package_versions', 'dependencies', 'vulnerabilities', 'package_vulnerabilities',
    'vulnerability_query_status',
)
OPTIONAL_FILES = ('package_popularity',)
BATCH = 500
DEPENDENCY_STATUS = {
    'provided': PackageVersion.DependencyStatus.COLLECTED,
    'not_provided': PackageVersion.DependencyStatus.NOT_PROVIDED,
}


class ImportDataError(Exception):
    """입력 자료가 없거나 저장할 수 없는 값이 있음."""


def load(data_dir):
    data = {}
    for stem in FILES + OPTIONAL_FILES:
        path = data_dir / f'{stem}.json'
        if not path.exists():
            if stem in OPTIONAL_FILES:
                data[stem] = []
                continue
            raise ImportDataError(f'필수 파일이 없습니다: {path}')
        try:
            data[stem] = json.loads(path.read_text(encoding='utf-8'))
        except ValueError as exc:
            raise ImportDataError(f'JSON을 읽을 수 없습니다: {path} ({exc})') from exc
    return data


def _moment(value):
    return parse_datetime(value) if value else None


def _save(model, objects, keys):
    """keys 기준 upsert. SQLite는 varchar 길이를 검사하지 않으므로 먼저 확인한다."""
    fields = [f for f in model._meta.concrete_fields if not f.auto_created]
    for column in fields:
        if isinstance(column, models.CharField):
            for obj in objects:
                if len(getattr(obj, column.attname) or '') > column.max_length:
                    raise ImportDataError(f'{model.__name__}.{column.name} 길이 초과: {obj}')
    updates = [f.name for f in fields if f.name not in keys]
    options = (
        {'update_conflicts': True, 'unique_fields': keys, 'update_fields': updates}
        if updates else {'ignore_conflicts': True}
    )
    model.objects.bulk_create(objects, batch_size=BATCH, **options)


def _sync_children(model, parent, values, parents, make):
    """parents의 하위 행을 values와 같게 맞춘다. values: {(parent_id, 값)}"""
    child = 'requirement' if model is PackageDependency else 'alias'
    existing = {
        (owner, value): pk
        for pk, owner, value in model.objects.values_list('pk', parent, child) if owner in parents
    }
    stale = [pk for key, pk in existing.items() if key not in values]
    for start in range(0, len(stale), BATCH):
        model.objects.filter(pk__in=stale[start:start + BATCH]).delete()
    _save(model, [make(key) for key in values if key not in existing], [parent, child])


def _import_packages(data):
    existing = {p.normalized_name: p for p in Package.objects.all()}
    popularity = {row['package']: row for row in data['package_popularity']}
    osv = {row['package']: row for row in data['vulnerability_query_status']}
    objects, stale = [], set()
    for row in data['packages']:
        name = row['normalized_name']
        previous, collected = existing.get(name), _moment(row['collected_at'])
        if previous and previous.collected_at > collected:
            stale.add(name)
            continue
        rank = popularity.get(name, {})
        checked = osv.get(name, {})
        osv_status = checked.get('status', Package.OsvStatus.NOT_QUERIED)
        osv_checked_at = _moment(checked.get('collected_at'))
        if previous and previous.osv_checked_at and (
            osv_checked_at is None or previous.osv_checked_at > osv_checked_at
        ):
            osv_status, osv_checked_at = previous.osv_status, previous.osv_checked_at
        objects.append(Package(
            name=row['name'], normalized_name=name, summary=row['summary'] or '',
            latest_version=row['latest_version'], latest_released_at=_moment(row['latest_released_at']),
            requires_python=row['requires_python'] or '',
            license_expression=row['license_expression'] or '', license_text=row['license'] or '',
            license_status=row['license_status'], keywords=row['keywords'] or '',
            classifiers=row['license_classifiers'] + row['classifiers'],
            project_urls=row['project_urls'] or {}, repository_url=row['repository_url'] or '',
            download_rank=rank.get('download_rank', previous.download_rank if previous else None),
            download_count=rank.get('download_count', previous.download_count if previous else None),
            osv_status=osv_status, osv_checked_at=osv_checked_at,
            source_url=row['source_url'], collected_at=collected,
        ))
    _save(Package, objects, ['normalized_name'])
    return stale


def _import_versions(data, package_ids, skip):
    # 최신 버전이 바뀌어도 이전에 수집한 의존성 상태를 '미수집'으로 되돌리지 않는다.
    collected = {
        (package, version): status
        for package, version, status in PackageVersion.objects.exclude(
            dependency_status=PackageVersion.DependencyStatus.NOT_COLLECTED,
        ).values_list('package_id', 'version', 'dependency_status')
    }
    objects, latest = [], set()
    for row in data['package_versions']:
        if row['package'] in skip:
            continue
        package = package_ids[row['package']]
        status = collected.get((package, row['version']), PackageVersion.DependencyStatus.NOT_COLLECTED)
        if row['is_latest'] and row['requires_dist_status'] in DEPENDENCY_STATUS:
            status = DEPENDENCY_STATUS[row['requires_dist_status']]
            latest.add((row['package'], row['version']))
        objects.append(PackageVersion(
            package_id=package, version=row['version'], normalized_version=normalize_version(row['version']),
            is_prerelease=row['is_prerelease'], released_at=_moment(row['released_at']),
            requires_python=row['requires_python'] or '', yanked_status=row['yanked_status'],
            yanked_reason=' / '.join(row['yanked_reasons']), dependency_status=status,
        ))
    _save(PackageVersion, objects, ['package', 'version'])
    return latest


def _import_dependencies(data, package_ids, latest):
    """의존성은 최신 버전만 저장한다."""
    version_ids = {
        (package, version): pk
        for pk, package, version in PackageVersion.objects.values_list('pk', 'package_id', 'version')
    }
    parents = {version_ids[(package_ids[name], version)] for name, version in latest}
    rows = {}
    for row in data['dependencies']:
        if (row['package'], row['version']) in latest:
            rows[(version_ids[(package_ids[row['package']], row['version'])], row['requirement'])] = row

    def make(key):
        row = rows[key]
        return PackageDependency(
            package_version_id=key[0], requirement=key[1], name=row['dependency_normalized_name'] or '',
            specifier=row['specifier'] or '', marker=row['marker'] or '', is_extra=row['is_optional_extra'],
        )

    _sync_children(PackageDependency, 'package_version_id', rows, parents, make)


def _import_vulnerabilities(data, package_ids):
    modified = dict(Vulnerability.objects.values_list('osv_id', 'modified_at'))
    fresh = {
        row['osv_id']: row for row in data['vulnerabilities']
        if row['osv_id'] not in modified or modified[row['osv_id']] <= _moment(row['modified_at'])
    }
    _save(Vulnerability, [
        Vulnerability(
            osv_id=osv_id, record_type=row['record_type'], alias_group_id=row['alias_group_id'],
            summary=row['summary'] or '', details=row['details'] or '', severity=row['severity_label'] or '',
            cvss=row['severity'], cwe_ids=row['cwe_ids'], references=row['references'],
            published_at=_moment(row['published_at']), modified_at=_moment(row['modified_at']),
            withdrawn_at=_moment(row['withdrawn_at']), source_url=row['source_url'],
            collected_at=_moment(row['collected_at']),
        ) for osv_id, row in fresh.items()
    ], ['osv_id'])

    aliases = {(osv_id, alias) for osv_id, row in fresh.items() for alias in row['aliases']}
    _sync_children(
        VulnerabilityAlias, 'vulnerability_id', dict.fromkeys(sorted(aliases)), set(fresh),
        lambda key: VulnerabilityAlias(vulnerability_id=key[0], alias=key[1]),
    )

    links = {}
    for row in data['package_vulnerabilities']:
        if row['osv_id'] in fresh:
            source = fresh[row['osv_id']]['affected']
            affected = [source[index] for index in row['affected_indexes']]
            links[(package_ids[row['package']], row['osv_id'])] = affected
    # 레코드 원문을 모두 받은 경우에만, 원문에서 빠진 '이번 자료의 패키지' 연결을 제거한다.
    imported = {package_ids[row['normalized_name']] for row in data['packages']}
    gone = [
        pk for pk, package, osv_id in PackageVulnerability.objects.values_list(
            'pk', 'package_id', 'vulnerability_id')
        if osv_id in fresh and package in imported and (package, osv_id) not in links
    ]
    for start in range(0, len(gone), BATCH):
        PackageVulnerability.objects.filter(pk__in=gone[start:start + BATCH]).delete()
    _save(PackageVulnerability, [
        PackageVulnerability(
            package_id=package, vulnerability_id=osv_id, affected=affected,
            fixed_versions=fixed_versions(affected),
        ) for (package, osv_id), affected in links.items()
    ], ['package', 'vulnerability'])
    return len(data['vulnerabilities']) - len(fresh)


def import_data(data_dir):
    """적재 후 {항목: 수}를 돌려준다. 입력 문제는 ImportDataError로 알린다."""
    data = load(data_dir)
    try:
        with transaction.atomic():
            stale_packages = _import_packages(data)
            package_ids = dict(Package.objects.values_list('normalized_name', 'pk'))
            latest = _import_versions(data, package_ids, stale_packages)
            _import_dependencies(data, package_ids, latest)
            stale_vulnerabilities = _import_vulnerabilities(data, package_ids)
            regrouped = regroup()
    except KeyError as exc:
        raise ImportDataError(f'자료에 필요한 필드나 참조가 없습니다: {exc}') from exc
    return {
        **{
            model.__name__: model.objects.count() for model in (
                Package, PackageVersion, PackageDependency, Vulnerability, VulnerabilityAlias,
                PackageVulnerability,
            )
        },
        '오래되어 건너뛴 패키지': len(stale_packages),
        '오래되어 건너뛴 취약점': stale_vulnerabilities,
        '그룹이 변경된 취약점': regrouped,
    }


def find_problems(data_dir=None):
    """저장된 카탈로그의 정합성 검사. {검사 이름: 위반 목록}

    data_dir을 주면 자료의 모든 레코드가 DB에 있는지도 확인한다.
    """
    problems = {}
    names = dict(Package.objects.values_list('pk', 'normalized_name'))
    versions = list(PackageVersion.objects.values_list('package_id', 'version', 'normalized_version'))
    problems['정규화 버전'] = [
        f'{names[p]} {v}' for p, v, normalized in versions if normalize_version(v) != normalized
    ]
    known = {(names[p], v) for p, v, _ in versions}
    problems['최신 버전 존재'] = [
        name for name, latest in Package.objects.values_list('normalized_name', 'latest_version')
        if (name, latest) not in known
    ]
    problems['미수집 버전의 의존성'] = list(PackageDependency.objects.exclude(
        package_version__dependency_status=PackageVersion.DependencyStatus.COLLECTED,
    ).values_list('requirement', flat=True)[:20])

    groups = current_groups()
    problems['별칭 그룹'] = [
        osv_id for osv_id, group in Vulnerability.objects.values_list('osv_id', 'alias_group_id')
        if groups[osv_id] != group
    ]
    links = set()
    problems['연결의 패키지 일치'], problems['수정 버전 파생값'] = [], []
    for package, osv_id, affected, fixed in PackageVulnerability.objects.values_list(
            'package__normalized_name', 'vulnerability_id', 'affected', 'fixed_versions').iterator():
        links.add((package, osv_id))
        if not affected or any(canonicalize_name(a['package']['name']) != package for a in affected):
            problems['연결의 패키지 일치'].append(f'{package} {osv_id}')
        if fixed_versions(affected) != fixed:
            problems['수정 버전 파생값'].append(f'{package} {osv_id}')
    # 카탈로그 밖 패키지를 분석하며 저장한 레코드는 연결이 없는 것이 정상이다.
    problems['연결 없는 취약점'] = list(
        Vulnerability.objects.filter(package_links=None, findings=None).values_list('osv_id', flat=True)[:20])

    if data_dir is not None:
        data = load(data_dir)
        problems['자료 누락: 패키지'] = sorted(
            {r['normalized_name'] for r in data['packages']} - set(names.values()))
        problems['자료 누락: 버전'] = sorted(
            {(r['package'], r['version']) for r in data['package_versions']} - known)
        problems['자료 누락: 취약점'] = sorted({r['osv_id'] for r in data['vulnerabilities']} - set(groups))
        problems['자료 누락: 연결'] = sorted(
            {(r['package'], r['osv_id']) for r in data['package_vulnerabilities']} - links)
    return problems
