"""파일끼리 버전이 다르거나 함께 설치할 수 없는 패키지를 찾는다. 판정은 줄의 버전 조건과 uv의 계산 결과로만 한다."""

import sys

from packaging.markers import InvalidMarker, Marker, UndefinedComparison, UndefinedEnvironmentName
from packaging.specifiers import SpecifierSet

from .resolver import CONFLICT, RESOLVED, same_version, usable_lines

DIFFERENT_VERSIONS = 'different_versions'
NOT_INSTALLABLE = 'not_installable'

_PLATFORMS = {
    'windows': {'sys_platform': 'win32', 'platform_system': 'Windows', 'os_name': 'nt'},
    'macos': {'sys_platform': 'darwin', 'platform_system': 'Darwin', 'os_name': 'posix'},
    'linux': {'sys_platform': 'linux', 'platform_system': 'Linux', 'os_name': 'posix'},
}


def _applies(line, environment):
    """이 환경에서 설치하는 줄인지. 알 수 없으면 설치한다고 본다."""
    if not line.environment_marker:
        return True
    python, platform = environment
    try:
        return Marker(line.environment_marker).evaluate({
            'python_version': '.'.join(python.split('.')[:2]), 'python_full_version': python,
            'implementation_name': sys.implementation.name, 'extra': '', **_PLATFORMS.get(platform, {})})
    except (InvalidMarker, UndefinedComparison, UndefinedEnvironmentName):
        return True


def _disagree(left, right):
    """두 줄이 요구하는 버전이 다른지. 둘 다 범위이면 uv의 계산에 맡긴다."""
    if left.pinned_version and right.pinned_version:
        return not same_version(left.pinned_version, right.pinned_version)
    pinned, other = (left, right) if left.pinned_version else (right, left)
    return bool(pinned.pinned_version) and not SpecifierSet(other.specifier).contains(
        pinned.pinned_version, prereleases=True)


def _entries(lines, file_set):
    result = []
    for line in lines:
        file, number = file_set.source_of(line.line_number)
        result.append({
            'package': line.normalized_name, 'dependency_file': file.pk, 'file': file.display_name,
            'line_number': number, 'specifier': line.specifier, 'version': line.pinned_version})
    return result


def _describe(entries):
    return ', '.join(f'{entry["file"]}의 {entry["package"]}{entry["specifier"]}' for entry in entries)


def find_conflicts(file_set, lines, environments, solutions, plans):
    """[{type, packages, message, entries, environments, fixed_by}]

    solutions는 지금 적힌 그대로의 계산 결과이다. fixed_by는 적용하면 함께 설치되는 안(plans)의 이름이다.
    """
    lines = usable_lines(lines)
    by_name, found = {}, {}
    for line in lines:
        by_name.setdefault(line.normalized_name, []).append(line)

    for environment, solution in zip(environments, solutions):
        different = set()
        for name, same in by_name.items():
            active = [line for line in same if _applies(line, environment)]
            clashing = [line for line in active if any(_disagree(line, other) for other in active if other is not line)]
            if clashing:
                different.add(name)
                found.setdefault((DIFFERENT_VERSIONS, (name,)), (clashing, []))[1].append(environment)
        # 없는 패키지는 항목의 error_code로 따로 알린다.
        if solution.status != CONFLICT or solution.error_code == 'package_not_found':
            continue
        names = {name for name in by_name if name in solution.mentioned}
        if names <= different and different:
            continue
        involved = [line for line in lines if line.normalized_name in names and _applies(line, environment)]
        found.setdefault((NOT_INSTALLABLE, tuple(sorted(names))), (involved, []))[1].append(environment)

    fixed_by = [
        plan['strategy'] for plan in plans
        if plan['environments'] and all(row['status'] == RESOLVED for row in plan['environments'])]
    result = []
    for (kind, names), (involved, where) in found.items():
        entries = _entries(involved, file_set)
        if kind == DIFFERENT_VERSIONS:
            message = f'{names[0]}의 버전이 서로 다릅니다. {_describe(entries)}'
        elif len(names) > 1:
            message = f'{", ".join(names)}: 적힌 버전으로는 같이 설치할 수 없습니다. {_describe(entries)}'
        elif names:
            message = f'{names[0]}: 적힌 버전을 팀의 Python과 운영체제에 설치할 수 없습니다. {_describe(entries)}'
        else:
            message = '파일의 패키지들을 같이 설치할 수 없습니다.'
        result.append({
            'type': kind, 'packages': list(names), 'message': message, 'entries': entries,
            'environments': [{'python_version': python, 'platform': platform} for python, platform in where],
            'fixed_by': fixed_by})
    return sorted(result, key=lambda row: (row['type'], row['packages']))
