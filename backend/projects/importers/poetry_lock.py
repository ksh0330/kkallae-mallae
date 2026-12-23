"""poetry.lock. 기본 묶음(main)의 패키지와 버전, 설치 조건을 읽는다."""

from packaging.utils import canonicalize_name

from .common import (
    GROUP_REASON, OTHER_INDEX_REASON, UNGROUPED_REASON, URL_REASON, check_count, load_toml, rows, table,
)
from .graph import install_markers


def _markers_from_dependencies(packages):
    """설치 조건이 패키지에 없는 예전 형식(2.1 이전)에서 의존 관계를 따라가 조건을 구한다."""
    by_name = {}
    for index, package in enumerate(packages):
        by_name.setdefault(canonicalize_name(package['name']), []).append(index)

    def dependencies_of(index):
        return [
            (found, value.get('markers') if isinstance(value, dict) and isinstance(value.get('markers'), str) else '')
            for name, values in table(packages[index], 'dependencies').items()
            for value in (values if isinstance(values, list) else [values])
            for found in by_name.get(canonicalize_name(name), [])]

    needed = {found for index in range(len(packages)) for found, _ in dependencies_of(index)}
    return install_markers([index for index in range(len(packages)) if index not in needed], dependencies_of)


def read_poetry_lock(content, result):
    data = load_toml(content, result.label)
    packages = [
        row for row in check_count(rows(data.get('package')))
        if isinstance(row.get('name'), str) and isinstance(row.get('version'), str)]
    has_groups = any(isinstance(package.get('groups'), list) for package in packages)
    markers = {} if has_groups else _markers_from_dependencies(packages)
    others, optional = {}, []
    for index, package in enumerate(packages):
        name, version = package['name'], package['version']
        # Poetry 1.4까지는 groups 대신 category가 있다.
        groups = package.get('groups') if has_groups else [package.get('category', 'main')]
        if not isinstance(groups, list) or 'main' not in groups:
            others.update(dict.fromkeys(map(str, groups if isinstance(groups, list) else [])))
            continue
        if package.get('optional') is True:
            optional.append(name)
            continue
        source = table(package, 'source')
        marker = package.get('markers', markers.get(index, ''))
        if isinstance(marker, dict):
            marker = marker.get('main', '')
        if source.get('type') == 'legacy':
            result.skip(f'{name} {version}', OTHER_INDEX_REASON)
        elif source:
            result.skip(f'{name} {version}', URL_REASON)
        else:
            result.add(f'{name}=={version}' + (f' ; {marker}' if isinstance(marker, str) and marker else ''))
    if others:
        result.skip(f'groups: {", ".join(others)}', GROUP_REASON, is_package=False)
    if optional:
        result.skip(f'optional: {", ".join(optional)}', GROUP_REASON, is_package=False)
    if packages and not has_groups and not any('category' in package for package in packages):
        result.skip('groups', UNGROUPED_REASON, is_package=False)
