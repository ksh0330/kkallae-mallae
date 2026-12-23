"""Pipfile.lock. 기본 묶음(default)의 패키지와 버전, 설치 조건을 읽는다."""

import json

from .common import (
    GROUP_REASON, OTHER_INDEX_REASON, SYNTAX_REASON, URL_REASON, UnreadableFile, check_count, rows, table,
)

_PYPI = ('https://pypi.org/simple', 'https://pypi.python.org/simple')
_ELSEWHERE = ('git', 'path', 'file', 'hg', 'svn', 'bzr')


def read_pipfile_lock(content, result):
    try:
        data = json.loads(content)
    except (ValueError, RecursionError):
        raise UnreadableFile('invalid_format', f'{result.label} 형식이 올바르지 않아 읽을 수 없습니다.') from None
    data = table({'': data}, '')
    sources = rows(table(data, '_meta').get('sources'))
    pypi = {source.get('name') for source in sources if str(source.get('url')).rstrip('/') in _PYPI}
    # index가 없는 패키지는 첫 번째 저장소에서 받는다.
    default = sources[0].get('name') if sources else None
    for name, value in check_count(table(data, 'default')).items():
        version = value.get('version') if isinstance(value, dict) else None
        shown = f'{name} {version}' if isinstance(version, str) else name
        if not isinstance(value, dict):
            result.skip(shown, SYNTAX_REASON)
        elif any(key in value for key in _ELSEWHERE):
            result.skip(shown, URL_REASON)
        elif sources and value.get('index', default) not in pypi:
            result.skip(shown, OTHER_INDEX_REASON)
        else:
            marker = value.get('markers')
            result.add(
                f'{name}{version if isinstance(version, str) and version != "*" else ""}'
                + (f' ; {marker}' if isinstance(marker, str) and marker else ''), shown=shown)
    groups = [key for key in data if key not in ('_meta', 'default') and data[key]]
    if groups:
        result.skip(f'groups: {", ".join(groups)}', GROUP_REASON, is_package=False)
