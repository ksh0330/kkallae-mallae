"""pyproject.toml. PEP 621의 [project]와 Poetry의 [tool.poetry]를 읽는다."""

import re

from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

from projects.validators import LAST_PATCH

from .common import GROUP_REASON, OTHER_INDEX_REASON, SYNTAX_REASON, URL_REASON, load_toml, requirement_name, table

_ELSEWHERE = ('git', 'path', 'url', 'file', 'workspace')
_OPERATOR = re.compile(r'\s*(\^|~(?!=)|[<>=!~]=?=?)?\s*([^\s,<>=!~^]+)\s*')


def _caret_or_tilde(operator, text):
    version = Version(text)
    release = list(version.release)
    if operator == '~':
        index = min(1, len(release) - 1)
    else:  # ^는 0이 아닌 첫 자리까지 고정한다
        index = next((i for i, number in enumerate(release) if number), len(release) - 1)
    upper = '.'.join(map(str, [*release[:index], release[index] + 1]))
    return f'>={text},<{upper}'


def poetry_specifier(text):
    """Poetry 버전 조건을 PEP 440 조건으로 바꾼다. 변경할 수 없으면 ValueError."""
    text = text.strip()
    if text in ('', '*'):
        return ''
    if '|' in text:
        raise ValueError(text)
    parts, position = [], 0
    while position < len(text):
        match = _OPERATOR.match(text, position)
        if not match:
            raise ValueError(text)
        operator, version = match.groups()
        if operator in ('^', '~'):
            try:
                parts.append(_caret_or_tilde(operator, version))
            except InvalidVersion:
                raise ValueError(text) from None
        else:
            parts.append(f'{"==" if operator in (None, "=") else operator}{version}')
        position = match.end()
        if position < len(text) and text[position] == ',':
            position += 1
    try:
        return str(SpecifierSet(','.join(parts)))
    except InvalidSpecifier:
        raise ValueError(text) from None


def python_marker(text):
    """Python 버전 조건을 marker로 바꾼다. 조건이 없으면 빈 문자열."""
    specifiers = SpecifierSet(poetry_specifier(text))
    return ' and '.join(sorted(
        f'python_full_version {spec.operator} "{spec.version}"' for spec in specifiers))


def _poetry_line(name, value):
    """(요구사항 줄, 못 읽은 이유, 설치되는 패키지인지)"""
    if isinstance(value, str):
        value = {'version': value}
    if not isinstance(value, dict):
        return '', SYNTAX_REASON, True
    if value.get('optional') is True:
        return '', GROUP_REASON, False
    if any(key in value for key in _ELSEWHERE):
        return '', URL_REASON, True
    if value.get('source'):
        return '', OTHER_INDEX_REASON, True
    extras = value.get('extras') or []
    try:
        specifier = poetry_specifier(value.get('version', ''))
        markers = [value.get('markers') or '', python_marker(value.get('python', ''))]
        joined = f'[{",".join(extras)}]' if extras else ''
    except (ValueError, TypeError, AttributeError):
        return '', SYNTAX_REASON, True
    markers = [marker for marker in markers if marker]
    marker = markers[0] if len(markers) == 1 else ' and '.join(f'({marker})' for marker in markers)
    return f'{name}{joined}{specifier}' + (f' ; {marker}' if marker else ''), '', True


def _read_poetry(dependencies, result):
    for name, values in dependencies.items():
        if canonicalize_name(name) == 'python':
            continue
        for value in values if isinstance(values, list) else [values]:
            version = value if isinstance(value, str) else value.get('version') if isinstance(value, dict) else None
            shown = f'{name} {version}' if isinstance(version, str) and version not in ('', '*') else name
            line, reason, is_package = _poetry_line(name, value)
            if reason:
                number = next((
                    n for n, text in enumerate(result.source_lines, 1)
                    if re.match(rf'\s*["\']?{re.escape(name)}["\']?\s*=', text)), None)
                result.skip(name if reason == GROUP_REASON else shown, reason, is_package=is_package, line_number=number)
            else:
                result.add(line, shown=shown)


def _python_version(text):
    """조건에 맞는 가장 낮은 Python의 마지막 버전. ">=3.11"이면 3.11의 마지막 버전이다. 정하지 못하면 빈 문자열."""
    try:
        allowed = SpecifierSet(poetry_specifier(text)) if text.strip() else None
    except (ValueError, InvalidSpecifier):
        return ''
    if not allowed or allowed.contains(f'3.0.{LAST_PATCH["3.0"]}'):  # 최소 버전을 정하지 않은 것과 같다
        return ''
    for minor, last in LAST_PATCH.items():  # 낮은 버전부터
        for patch in range(last, -1, -1):
            if allowed.contains(f'{minor}.{patch}'):
                return f'{minor}.{patch}'
    return ''


def read_project_info(content):
    """프로젝트를 만들 때 채울 {name, description, python_version, requires_python}. 적혀 있지 않으면 빈 문자열이다."""
    data = load_toml(content, 'pyproject.toml')
    project, poetry = table(data, 'project'), table(data, 'tool', 'poetry')
    python = table(poetry, 'dependencies').get('python')

    def text(*values):
        found = next((value for value in values if isinstance(value, str) and value.strip()), '')
        return ' '.join(found.replace('\x00', '').split())

    requires_python = text(project.get('requires-python'), python)
    return {
        'name': text(project.get('name'), poetry.get('name'))[:100],
        'description': text(project.get('description'), poetry.get('description'))[:1000],
        'python_version': _python_version(requires_python), 'requires_python': requires_python[:100],
    }


def read_pyproject(content, result):
    data = load_toml(content, result.label)
    project, tool = table(data, 'project'), table(data, 'tool')
    poetry = table(tool, 'poetry')

    sources = {canonicalize_name(name) for name in table(tool, 'uv', 'sources')}
    # Poetry 2는 [project]의 패키지를 어디서 받을지를 [tool.poetry.dependencies]에 적는다.
    poetry_dependencies = table(poetry, 'dependencies')
    dependencies = project.get('dependencies')
    if isinstance(dependencies, list):
        sources |= {
            canonicalize_name(name) for name, value in poetry_dependencies.items()
            if isinstance(value, dict) and (value.get('source') or any(key in value for key in _ELSEWHERE))}
        for text in dependencies:
            if canonicalize_name(requirement_name(text)) in sources:
                result.skip(text, OTHER_INDEX_REASON)
            else:
                result.add(text)
    else:
        dynamic = project.get('dynamic')
        if isinstance(dynamic, list) and 'dependencies' in dynamic and not poetry_dependencies:
            result.skip('dependencies', '패키지 목록이 다른 파일에 있습니다. 그 파일을 올려 주세요.')
        _read_poetry(poetry_dependencies, result)

    for label, groups in [
        ('project.optional-dependencies', table(project, 'optional-dependencies')),
        ('dependency-groups', table(data, 'dependency-groups')),
        ('tool.poetry.group', table(poetry, 'group')),
        ('tool.pdm.dev-dependencies', table(tool, 'pdm', 'dev-dependencies')),
    ]:
        if groups:
            result.skip(f'{label}: {", ".join(groups)}', GROUP_REASON, is_package=False)
    for label, value in [
        ('tool.poetry.dev-dependencies', poetry.get('dev-dependencies')),
        ('tool.uv.dev-dependencies', table(tool, 'uv').get('dev-dependencies')),
    ]:
        if value:
            result.skip(label, GROUP_REASON, is_package=False)
