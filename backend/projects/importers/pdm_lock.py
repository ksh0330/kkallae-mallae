"""pdm.lock. 기본 묶음(default)의 패키지와 버전, 설치 조건을 읽는다."""

from .common import GROUP_REASON, UNGROUPED_REASON, URL_REASON, check_count, load_toml, rows

_ELSEWHERE = ('git', 'hg', 'svn', 'path', 'url')


def read_pdm_lock(content, result):
    packages = [
        row for row in check_count(rows(load_toml(content, result.label).get('package')))
        if isinstance(row.get('name'), str) and isinstance(row.get('version'), str)]
    has_groups = any(isinstance(package.get('groups'), list) for package in packages)
    others = {}
    for package in packages:
        groups = package.get('groups')
        if has_groups and 'default' not in (groups if isinstance(groups, list) else []):
            others.update(dict.fromkeys(map(str, groups if isinstance(groups, list) else [])))
            continue
        name, version, marker = package['name'], package['version'], package.get('marker')
        if any(key in package for key in _ELSEWHERE):
            result.skip(f'{name} {version}', URL_REASON)
        else:
            result.add(f'{name}=={version}' + (f' ; {marker}' if isinstance(marker, str) and marker else ''))
    if others:
        result.skip(f'groups: {", ".join(others)}', GROUP_REASON, is_package=False)
    if packages and not has_groups:
        result.skip('groups', UNGROUPED_REASON, is_package=False)
