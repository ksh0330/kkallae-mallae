"""uv.lock. 프로젝트의 기본 의존성부터 따라가 실제로 설치되는 패키지와 버전만 읽는다."""

from packaging.utils import canonicalize_name

from .common import GROUP_REASON, OTHER_INDEX_REASON, URL_REASON, check_count, load_toml, rows, table
from .graph import install_markers

_PYPI = 'https://pypi.org/simple'
_OWN = ('virtual', 'editable')  # 이 프로젝트나 같은 작업 공간의 코드


def _text(value):
    return value if isinstance(value, str) else ''


def read_uv_lock(content, result):
    packages = [
        row for row in check_count(rows(load_toml(content, result.label).get('package'))) if _text(row.get('name'))]
    by_name = {}
    for index, package in enumerate(packages):
        by_name.setdefault(package['name'], []).append(index)
    own = {index for index, package in enumerate(packages) if any(key in table(package, 'source') for key in _OWN)}
    top = [index for index in sorted(own) if '.' in table(packages[index], 'source').values()]

    def find(dependency):
        """의존성이 가리키는 패키지의 번호. 버전이 여러 개면 lock에 적힌 버전을 고른다."""
        version = _text(dependency.get('version'))
        return [
            index for index in by_name.get(_text(dependency.get('name')), [])
            if version in ('', packages[index].get('version'))]

    def dependencies_of(item):
        index, extra = item
        package = packages[index]
        listed = table(package, 'optional-dependencies').get(extra) if extra else package.get('dependencies')
        following = []
        for dependency in rows(listed):
            extras = dependency.get('extra')
            for found in find(dependency):
                for name in ['', *(extras if isinstance(extras, list) else [])]:
                    if isinstance(name, str):
                        following.append(((found, name), _text(dependency.get('marker'))))
        return following

    roots = top or sorted(own)
    markers = install_markers([(index, '') for index in roots], dependencies_of)
    installed = sorted(
        ((packages[index], marker) for (index, extra), marker in markers.items() if not extra and index not in own),
        key=lambda pair: (canonicalize_name(pair[0]['name']), _text(pair[0].get('version'))))
    for package, marker in installed:
        name, version = package['name'], _text(package.get('version'))
        registry = table(package, 'source').get('registry')
        if registry is None:
            result.skip(f'{name} {version}', URL_REASON)
        elif registry != _PYPI:
            result.skip(f'{name} {version}', OTHER_INDEX_REASON)
        else:
            result.add(f'{name}=={version}' + (f' ; {marker}' if marker else ''))

    for index in roots:
        for key in ('optional-dependencies', 'dev-dependencies'):
            groups = table(packages[index], key)
            if groups:
                result.skip(f'{key}: {", ".join(groups)}', GROUP_REASON, is_package=False)
