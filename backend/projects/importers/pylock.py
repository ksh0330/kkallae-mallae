"""pylock.toml(PEP 751). 묶음을 고르지 않고 설치할 때의 패키지와 버전, 설치 조건을 읽는다."""

import re
from itertools import product

from packaging.markers import InvalidMarker, Marker, UndefinedComparison, UndefinedEnvironmentName
from packaging.version import InvalidVersion

from .common import GROUP_REASON, OTHER_INDEX_REASON, SYNTAX_REASON, URL_REASON, check_count, load_toml, rows

_PYPI = 'https://pypi.org/simple'
_ELSEWHERE = ('vcs', 'directory', 'archive')
_GROUP = re.compile(r'''(["'])([^"']*)\1\s+(not\s+)?in\s+(extras|dependency_groups)\b''')
_TRUE, _FALSE = 'python_version >= "0"', 'python_version < "0"'
_PLATFORMS = (('win32', 'nt', 'Windows'), ('darwin', 'posix', 'Darwin'), ('linux', 'posix', 'Linux'))
_PYTHONS = [f'3.{minor}' for minor in range(8, 16)]


def _default_marker(marker, groups):
    """묶음 조건을 기본 설치 기준의 참·거짓으로 바꾼 marker."""
    def decide(match):
        chosen = match[4] == 'dependency_groups' and match[2] in groups
        return _FALSE if chosen == bool(match[3]) else _TRUE

    changed = _GROUP.sub(decide, marker)
    return '' if changed == _TRUE else changed


def _is_never(marker):
    """어느 운영체제와 Python에서도 설치되지 않는지."""
    try:
        condition = Marker(marker)
        return not any(
            condition.evaluate({
                'sys_platform': system, 'os_name': name, 'platform_system': platform,
                'python_version': python, 'python_full_version': f'{python}.0'})
            for (system, name, platform), python in product(_PLATFORMS, _PYTHONS))
    except (InvalidMarker, UndefinedComparison, UndefinedEnvironmentName, InvalidVersion, RecursionError):
        return False


def read_pylock(content, result):
    data = load_toml(content, result.label)
    defaults = data.get('default-groups')
    defaults = defaults if isinstance(defaults, list) else []
    left_out = []
    for package in check_count(rows(data.get('packages'))):
        name, version = package.get('name'), package.get('version')
        if not isinstance(name, str):
            continue
        shown = f'{name} {version}' if isinstance(version, str) else name
        original = package.get('marker')
        original = original if isinstance(original, str) else ''
        marker = _default_marker(original, defaults)
        index = package.get('index')
        if marker != original and _is_never(marker):
            left_out.append(name)
        elif any(key in package for key in _ELSEWHERE):
            result.skip(shown, URL_REASON)
        elif isinstance(index, str) and index.rstrip('/') != _PYPI:
            result.skip(shown, OTHER_INDEX_REASON)
        elif not isinstance(version, str):
            result.skip(shown, SYNTAX_REASON)
        else:
            result.add(f'{name}=={version}' + (f' ; {marker}' if marker else ''), shown=shown)
    if left_out:
        result.skip(f'packages: {", ".join(left_out)}', GROUP_REASON, is_package=False)
