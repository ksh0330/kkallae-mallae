"""Dockerfile. Python 버전과 RUN의 pip install만 읽는다. 명령은 글자로만 읽고 실행하지 않는다."""

import json
import re
import shlex

from .common import OTHER_INDEX_REASON, SYNTAX_REASON, URL_REASON

COMMAND_REASON = 'pip install이 아닌 명령이라 확인하지 않았습니다.'
INSTALLER_REASON = 'pip install이 아닌 방법으로 설치하는 패키지라 확인하지 못했습니다. 그 도구의 파일을 올려 주세요.'
FILE_REASON = '패키지 목록이 다른 파일에 있습니다. 그 파일을 올려 주세요.'
CONSTRAINT_REASON = '버전을 제한하는 다른 파일은 반영하지 않았습니다.'
VARIABLE_REASON = '값을 알 수 없는 변수가 있어 읽을 수 없습니다.'
IMAGE_REASON = '이 이미지에 이미 들어 있는 패키지는 확인하지 못했습니다.'

MAX_VALUE = 2000
_PYPI = ('https://pypi.org/simple', 'https://pypi.python.org/simple')
_ESCAPE = re.compile(r'#\s*escape\s*=\s*(\S)\s*', re.I)
_VARIABLE = re.compile(r'\$(?:(\w+)|\{(\w+)(?::?-([^}]*))?\})')
_PYTHON_TAG = re.compile(r'(\d+\.\d+(?:\.\d+)?)(?![\d.])')
_PIP = re.compile(r'(?:.*/)?pip(?:\d+(?:\.\d+)?)?')
_PYTHON = re.compile(r'(?:.*/)?python(?:\d+(?:\.\d+)?)?')
_INSTALLERS = {
    'poetry': ('install', 'add'), 'uv': ('sync', 'add'), 'pdm': ('install', 'sync', 'add'), 'pipenv': ('install', 'sync'),
    'conda': ('install', 'create', 'env'), 'mamba': ('install', 'create', 'env'), 'micromamba': ('install', 'create'),
    'pipx': ('install',), 'easy_install': ('',),
}
_OPERATORS = re.compile(r'[;&|()\n]+')
# 값을 따로 받는 pip install 옵션
_VALUED = {
    '-r', '--requirement', '-c', '--constraint', '-e', '--editable', '-i', '--index-url', '--extra-index-url', '-f',
    '--find-links', '-t', '--target', '--prefix', '--root', '--src', '--platform', '--python-version', '--implementation',
    '--abi', '--trusted-host', '--timeout', '--retries', '--cache-dir', '--progress-bar', '--no-binary', '--only-binary',
    '--proxy', '--upgrade-strategy', '--log', '--cert', '--client-cert', '--python', '-p', '--root-user-action',
    '--report', '-C', '--config-settings', '--global-option', '--exists-action', '--use-feature', '--index-strategy',
}
_SHORT = ('-r', '-c', '-e', '-i', '-f', '-t')


def _instructions(content):
    """(시작 줄 번호, 이름, 내용). 이어지는 줄은 합치고 주석은 뺀다."""
    lines = content.splitlines()
    first = _ESCAPE.fullmatch(lines[0].strip()) if lines else None
    escape = first[1] if first else '\\'
    start, parts, number = None, [], 0
    while number < len(lines):
        line = lines[number]
        number += 1
        if line.lstrip().startswith('#') or (not line.strip() and start is None):
            continue
        start = start or number
        text = line.rstrip()
        if text.endswith(escape):
            parts.append(text[:-1])
            continue
        parts.append(text)
        name, _, rest = ' '.join(parts).strip().partition(' ')
        documents = re.findall(r'<<-?\s*["\']?(\w+)["\']?', rest) if name.upper() in ('RUN', 'COPY', 'ADD') else []
        body = []
        for word in documents:
            while number < len(lines) and lines[number].strip() != word:
                body.append(lines[number])
                number += 1
            number += 1
        # RUN <<EOF 아래의 줄은 명령이고, RUN python <<EOF 아래의 줄은 그 프로그램의 입력이다.
        if documents and re.fullmatch(r'(?:\S*/)?(?:(?:ba|da|a)?sh)?\s*<<\S+', rest.strip()):
            rest = ' ; '.join(
                line for line in re.sub(r'\\\n', ' ', '\n'.join(body)).split('\n') if line.strip() and not line.lstrip().startswith('#'))
        yield start, name.upper(), rest.strip()
        start, parts = None, []
    if parts:
        name, _, rest = ' '.join(parts).strip().partition(' ')
        yield start, name.upper(), rest.strip()


def _expand(text, variables):
    """기본값을 아는 변수만 바꾼다."""
    def value(match):
        found = variables.get(match[1] or match[2]) or match[3]
        return match[0] if found is None else found
    # ENV A=$A$A처럼 되풀이하면 값이 끝없이 커진다.
    if sum(len(variables.get(match[1] or match[2]) or '') for match in _VARIABLE.finditer(text)) > MAX_VALUE:
        return text
    return _VARIABLE.sub(value, text)


def _assignments(text):
    try:
        words = shlex.split(text)
    except ValueError:
        return {}
    return dict(word.split('=', 1) for word in words if '=' in word)


def _commands(text):
    """RUN의 명령마다 단어 목록. 읽을 수 없으면 None."""
    if text.startswith('['):
        try:
            words = json.loads(text)
        except (ValueError, RecursionError):
            words = None
        if isinstance(words, list) and all(isinstance(word, str) for word in words):
            if len(words) == 3 and re.fullmatch(r'(?:.*/)?(?:ba|da|a)?sh', words[0]) and words[1].endswith('c'):
                return _commands(words[2]) if not words[2].startswith('[') else None
            return [words]
    lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
    lexer.whitespace_split, lexer.commenters = True, ''
    commands, skip_next = [[]], False
    try:
        for word in lexer:
            if skip_next:
                skip_next = False
            elif re.fullmatch(r'[<>&|]*[<>][<>&|]*', word):  # 출력 방향. 뒤의 단어는 파일이다
                if commands[-1] and commands[-1][-1].isdigit():
                    commands[-1].pop()
                skip_next = True
            elif _OPERATORS.fullmatch(word):
                commands.append([])
            else:
                commands[-1].append(word)
    except ValueError:
        return None
    return [command for command in commands if command]


def _pip_arguments(words):
    """pip install 뒤의 단어들. pip install이 아니면 None."""
    while words and (words[0] in ('sudo', 'exec', 'env') or re.fullmatch(r'\w+=.*', words[0], re.S)):
        words = words[1:]
    if len(words) > 2 and _PYTHON.fullmatch(words[0]) and words[1] == '-m':
        words = words[2:]
    if words and words[0].rpartition('/')[2] == 'uv':
        words = words[1:]
    if not words or not _PIP.fullmatch(words[0]):
        return None
    rest = words[1:]
    while rest and rest[0].startswith('-'):  # pip --no-cache-dir install
        rest = rest[2:] if rest[0] in _VALUED else rest[1:]
    return rest[1:] if rest and rest[0] == 'install' else None


def _uses_installer(words):
    names = [word.rpartition('/')[2] for word in words]
    return any(
        name in _INSTALLERS and (_INSTALLERS[name] == ('',) or any(word in _INSTALLERS[name] for word in names[index + 1:]))
        for index, name in enumerate(names))


def _read_pip(words, number, result):
    packages, elsewhere = [], False
    words = iter(words)
    for word in words:
        if not word.startswith('-'):
            packages.append(word)
            continue
        option, equals, value = word.partition('=')
        if not word.startswith('--') and word[:2] in _SHORT and len(word) > 2:
            option, value = word[:2], word[2:].removeprefix('=')
        elif option in _VALUED and not equals:
            value = next(words, '')
        if option in ('-r', '--requirement'):
            result.skip(f'pip install -r {value}', FILE_REASON, line_number=number)
        elif option in ('-c', '--constraint'):
            result.skip(f'pip install -c {value}', CONSTRAINT_REASON, is_package=False, line_number=number)
        elif option in ('-e', '--editable'):
            result.skip(f'pip install -e {value}', URL_REASON, line_number=number)
        elif option in ('-i', '--index-url', '--extra-index-url'):
            elsewhere = elsewhere or value.rstrip('/') not in _PYPI
    for package in packages:
        if '$' in package or '`' in package:
            result.skip(package, VARIABLE_REASON, line_number=number)
        elif elsewhere:
            result.skip(package, OTHER_INDEX_REASON, line_number=number)
        else:
            result.add(package, line_number=number)


def read_dockerfile(content, result):
    variables, stages = {}, set()
    for number, name, text in _instructions(content):
        if name == 'ARG' or (name == 'ENV' and '=' in text):
            variables.update(_assignments(_expand(text, variables)))
        elif name == 'ENV':
            key, _, value = text.partition(' ')
            variables[key] = _expand(value.strip(), variables)
        elif name == 'FROM':
            words = [word for word in _expand(text, variables).split() if not word.startswith('--')]
            image = words[0] if words else ''
            repository, _, tag = image.partition('@')[0].rpartition('/')[2].partition(':')
            version = _PYTHON_TAG.match(tag) if repository == 'python' else None
            if version:
                result.python_version = version[1]
            elif image.lower() not in stages and image != 'scratch':
                result.skip(f'FROM {image}', IMAGE_REASON, is_package=False, line_number=number)
            if len(words) == 3 and words[1].upper() == 'AS':
                stages.add(words[2].lower())
        elif name == 'RUN':
            text = re.sub(r'^(?:--\w+(?:=\S+)?\s+)+', '', text)
            commands = _commands(_expand(text, variables))
            if commands is None:
                result.skip(f'RUN {text}', SYNTAX_REASON, line_number=number)
                continue
            others = []
            for words in commands:
                arguments = _pip_arguments(words)
                if arguments is not None:
                    _read_pip(arguments, number, result)
                elif _uses_installer(words):
                    result.skip(' '.join(words), INSTALLER_REASON, line_number=number)
                else:
                    others.append(' '.join(words))
            if others:
                result.skip(f'RUN {" && ".join(others)}', COMMAND_REASON, is_package=False, line_number=number)
