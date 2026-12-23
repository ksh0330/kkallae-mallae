"""conda의 environment.yml. pip 항목만 읽고 conda 패키지는 확인하지 못했다고 알린다.

YAML 전체가 아니라 conda가 만드는 줄 단위 목록만 읽는다. 읽을 수 없는 줄은 이유를 남긴다.
"""

import re

from .common import SYNTAX_REASON, UnreadableFile

CONDA_REASON = 'conda로 설치하는 패키지라 PyPI 기록으로 확인할 수 없습니다. pip 항목만 확인합니다.'
PYTHON_REASON = 'Python 버전은 프로젝트에 적은 값을 씁니다.'
PIP_REASON = '설치 도구라 확인하지 않았습니다.'

_COMMENT = re.compile(r'(?:^|\s)#.*')
_ITEM = re.compile(r'(\s*)-\s+(.*)')
_NAME = re.compile(r'(?:[^\s:]+::)?([A-Za-z0-9._-]+)')


def _unquote(text):
    return text[1:-1] if len(text) > 1 and text[0] == text[-1] and text[0] in '\'"' else text


def _skip_conda(text, number, result):
    match = _NAME.match(text)
    name = match[1].lower() if match else ''
    if name == 'python':
        result.skip(text, PYTHON_REASON, is_package=False, line_number=number)
    elif name == 'pip':
        result.skip(text, PIP_REASON, is_package=False, line_number=number)
    else:
        result.skip(text, CONDA_REASON, line_number=number)


def read_conda(content, result):
    inside, pip_indent, found = False, None, False
    for number, raw in enumerate(content.splitlines(), 1):
        line = _COMMENT.sub('', raw).rstrip()
        if not line.strip() or line.strip() == '---':
            continue
        if not line[0].isspace() and line[0] != '-':
            key, _, value = line.partition(':')
            inside, pip_indent = _unquote(key.strip()) == 'dependencies', None
            found = found or inside
            if inside and value.strip() not in ('', '[]'):
                raise UnreadableFile(
                    'invalid_format', f'{number}번째 줄을 읽을 수 없습니다. dependencies를 한 줄에 하나씩 적어 주세요.')
            continue
        if not inside:
            continue
        item = _ITEM.fullmatch(line)
        if not item:
            result.skip(line.strip(), SYNTAX_REASON, line_number=number)
            continue
        indent, text = len(item[1]), _unquote(item[2].strip())
        if pip_indent is not None and indent > pip_indent:
            result.add(text, line_number=number)
            continue
        pip_indent = None
        if re.fullmatch(r'["\']?pip["\']?\s*:', text):
            pip_indent = indent
        else:
            _skip_conda(text, number, result)
    if not found:
        raise UnreadableFile('invalid_format', 'conda 환경 파일이 아닙니다. dependencies 목록을 찾지 못했습니다.')
