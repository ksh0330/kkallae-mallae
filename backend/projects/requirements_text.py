"""추가 요청 입력, 의존성 파일 수정, 내보내기에 쓰는 텍스트 처리. DB와 외부 조회를 쓰지 않는다."""

import re
import shlex

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from analysis.requirements_parser import (
    PARSE_ERROR, UNSUPPORTED, RequirementsFileError, parse_requirements,
)
from projects.importers.common import MAX_TEXT, OPTION_REASON, SYNTAX_REASON, URL_REASON

_INSTALL_COMMAND = re.compile(
    r'^(?:[$>]\s*)?(?:(?:python3?|py)\s+-m\s+)?(?:uv\s+)?pip3?\s+install(?:\s+|$)', re.IGNORECASE,
)
_INSTALLING_OPTION = re.compile(r'-r|-e|--requirement|--editable')
_NEWLINE = re.compile(r'(\r\n|\r|\n)')
_COMMENT = re.compile(r'(?<!\S)#.*')


class InvalidRequestText(ValueError):
    """추가 요청으로 받을 수 없는 입력. 메시지를 사용자에게 보여준다."""


def _format(name, extras, specifier, marker):
    extras = f'[{",".join(sorted(extras))}]' if extras else ''
    return f'{name}{extras}{specifier}' + (f' ; {marker}' if marker else '')


def parse_request_text(raw_text):
    """`pip install 패키지` 한 줄이나 요구사항 한 개를 정규화한 요구사항으로 바꾼다."""
    text = raw_text.strip()
    if not text or _NEWLINE.search(text):
        raise InvalidRequestText('패키지를 한 줄에 하나만 입력하세요.')

    command = _INSTALL_COMMAND.match(text)
    if command:
        try:
            tokens = shlex.split(text[command.end():])
        except ValueError as exc:
            raise InvalidRequestText('따옴표가 올바르게 닫혔는지 확인하세요.') from exc
    else:
        quoted = len(text) > 1 and text[0] == text[-1] and text[0] in '\'"'
        tokens = [text[1:-1].strip() if quoted else text]
    if any(re.search(r'(?:^|\s)-', token) for token in tokens):
        raise InvalidRequestText('옵션 없이 패키지만 입력하세요.')
    if len(tokens) != 1:
        raise InvalidRequestText('패키지를 하나만 입력하세요. 예: requests>=2.32')

    lines = parse_requirements(tokens[0])
    if len(lines) != 1 or lines[0].input_status == PARSE_ERROR:
        raise InvalidRequestText('패키지 이름과 버전 조건을 확인하세요. 예: requests>=2.32')
    line = lines[0]
    if line.input_status == UNSUPPORTED:
        raise InvalidRequestText('URL이나 로컬 경로는 요청할 수 없습니다. PyPI 패키지 이름을 입력하세요.')
    if '===' in line.specifier:
        raise InvalidRequestText('=== 조건은 쓸 수 없습니다. ==로 입력하세요.')
    return _format(line.package_name, line.extras, line.specifier, line.environment_marker)


def _named_lines(content):
    return _named(parse_requirements(content))


def _named(lines):
    return [line for line in lines if line.normalized_name]


def count_packages(content):
    """패키지로 읽을 수 있는 줄 수. 주석, 옵션, URL만 있으면 0."""
    try:
        return len(_named_lines(content))
    except RequirementsFileError:
        return 0


def unread_lines(content):
    """requirements 줄 가운데 패키지로 읽지 못한 줄 [{line_number, text, reason, is_package}]. 저장하지 않고 원문에서 계산한다.

    다른 형식을 바꾸면서 넣지 못한 항목은 DependencyFile.unread에 따로 있다.
    """
    try:
        lines = [line for line in parse_requirements(content) if not line.normalized_name]
    except RequirementsFileError:
        return []
    result = []
    for line in lines:
        text = ' '.join(line.raw_line.split())
        is_option = text.startswith('-') or ' --' in text
        if line.input_status == PARSE_ERROR:
            reason = SYNTAX_REASON
        else:
            reason = OPTION_REASON if is_option else URL_REASON
        result.append({
            'line_number': line.line_number,
            'text': text if len(text) <= MAX_TEXT else f'{text[:MAX_TEXT - 1]}…',
            'reason': reason,
            # 설치 주소를 바꾸는 옵션은 패키지가 아니지만 -r과 -e는 패키지를 설치한다.
            'is_package': not text.startswith('-') or bool(_INSTALLING_OPTION.match(text)),
        })
    return result


def apply_requirement(content, requirement):
    """요구사항을 반영한 새 내용. 같은 패키지의 줄은 교체하고 다른 줄과 주석은 그대로 둔다.

    버전 조건이 없는 요청이 기존 버전 조건을 지우지 않게 하고, 기존 extras도 유지한다.
    """
    new = Requirement(requirement)
    name = canonicalize_name(new.name)
    matches = [line for line in _named_lines(content) if line.normalized_name == name]
    if matches and not new.specifier and not new.marker:
        if all(new.extras <= set(line.extras) for line in matches):
            return content

    # [줄, 줄바꿈, 줄, 줄바꿈, ..., 마지막 줄]
    parts = _NEWLINE.split(content)
    newline = parts[1] if len(parts) > 1 else '\n'
    if not matches:
        # 마지막 줄이 역슬래시로 이어지면 새 줄이 거기에 붙으므로 빈 줄을 하나 둔다.
        gap = newline if content and not content.endswith(('\r', '\n')) else ''
        if _NEWLINE.sub('', parts[-1] or ''.join(parts[-3:-2])).endswith('\\'):
            gap += newline
        return f'{content}{gap}{requirement}{newline}'

    extras = new.extras.union(*(line.extras for line in matches))
    for index, line in reversed(list(enumerate(matches))):
        if not new.specifier:
            # 버전을 정하지 않은 요청은 줄마다 기존 버전 조건과 환경 조건을 유지한다.
            text = _format(
                new.name, new.extras.union(line.extras), line.specifier,
                line.environment_marker or str(new.marker or ''),
            )
        elif index:
            text = ''
        else:
            text = _format(new.name, extras, str(new.specifier), str(new.marker or ''))
        start = (line.line_number - 1) * 2
        end = start + line.raw_line.count('\n') * 2
        comment = _COMMENT.search(parts[end])
        if text or comment:
            parts[start:end + 1] = ['  '.join(filter(None, [text, comment and comment.group()]))]
        else:
            del parts[start:end + 2]
    return ''.join(parts)


def find_existing(content, requirement):
    """파일에 이미 있는 같은 패키지 {line_number, requirement, is_same}. 없으면 None.

    is_same은 요청을 반영해도 파일이 바뀌지 않는지이다. 여러 줄에 있으면 첫 줄을 알린다.
    """
    new = Requirement(requirement)
    try:
        matches = [line for line in _named_lines(content) if line.normalized_name == canonicalize_name(new.name)]
    except RequirementsFileError:
        return None
    if not matches:
        return None
    changed = parse_requirements(apply_requirement(content, requirement))
    before = [(line.extras, line.specifier, line.environment_marker) for line in matches]
    after = [
        (line.extras, line.specifier, line.environment_marker) for line in changed
        if line.normalized_name == matches[0].normalized_name]
    first = matches[0]
    return {
        'line_number': first.line_number,
        'requirement': _format(first.package_name, first.extras, first.specifier, first.environment_marker),
        'is_same': before == after,
    }


def can_pin(lines, requirement):
    """버전과 환경 조건 없이 요청했고 파일에도 없는 패키지인지. 사용자가 적은 조건은 바꾸지 않는다."""
    new = Requirement(requirement)
    name = canonicalize_name(new.name)
    return not (new.specifier or new.marker or any(
        line.normalized_name == name for line in lines))


def pin_requirement(requirement, version):
    new = Requirement(requirement)
    return _format(new.name, new.extras, f'=={version}', '')


def build_requirements(files):
    """지금 파일을 합친 requirements.txt 내용. 파일이 하나면 그대로이고, 여럿이면 패키지 줄만 모은다."""
    if len(files.files) == 1:
        return files.raw_content
    named, specifiers = _named(files.parse()), {}
    for line in named:
        if line.specifier:
            specifiers.setdefault((line.normalized_name, line.environment_marker), set()).add(line.specifier)
    different = sorted({name for (name, _), values in specifiers.items() if len(values) > 1})
    header = [f'# {", ".join(file.display_name for file in files.files)}을 합친 내용입니다.']
    if different:
        header.append(f'# 파일마다 버전 조건이 다른 패키지: {", ".join(different)}')
    rows = [_format(line.package_name, line.extras, line.specifier, line.environment_marker) for line in named]
    return '\n'.join([*header, *dict.fromkeys(rows)]) + '\n'


def build_constraints(lines):
    """constraints.txt 내용. lines는 parse_requirements()의 결과이다. 허용되지 않는 extras, 옵션, URL을 빼고 버전 조건은 바꾸지 않는다."""
    named = _named(lines)
    constraints = [
        _format(line.package_name, (), line.specifier, line.environment_marker)
        for line in named if line.specifier
    ]
    open_names = sorted({line.normalized_name for line in named if not line.specifier})
    excluded = [line.line_number for line in lines if not line.normalized_name]

    header = ['# 팀의 의존성 기준. 안전이나 호환성을 보장하지 않습니다.']
    if open_names:
        header.append(f'# 버전 조건이 없는 패키지: {", ".join(open_names)}')
    if excluded:
        header.append(f'# 옮기지 않은 줄(옵션, URL, 해석 불가): {", ".join(map(str, excluded))}')
    return '\n'.join([*header, *dict.fromkeys(constraints)]) + '\n'


def build_agents(lines, python_version, platforms, security=None, *, still_affected=(), missing=()):
    """AGENTS.md에 붙일 문구. security는 이 내용을 분석한 결과 {줄 번호: security_status}이고, 분석한 적이 없으면 None이다.
    still_affected는 지난 분석에서 취약점이 나왔고 그대로 남은 줄, missing은 PyPI에 없는 버전을 적은 줄의 번호이다.

    에이전트가 지시로 읽을 수 있으므로 사용자가 자유롭게 쓴 글(이름, 설명, 목적, 주석, marker의
    문자열)은 넣지 않고, 형식이 정해진 패키지 이름과 버전 조건만 넣는다.
    """
    packages, has_affected = [], False
    for line in _named(lines):
        # ===은 임의의 문자열을 허용한다.
        specifier = '' if '===' in line.specifier else line.specifier
        note = ' (일부 환경에만 적용)' if line.environment_marker else ''
        if not specifier:
            note += ' (버전 조건은 requirements.txt 확인)' if line.specifier else ' (버전 조건 없음)'
        result = None if security is None else security.get(line.line_number, 'not_evaluated')
        if line.line_number in missing:
            note += ' (PyPI에 없는 버전, 확인 필요)'
        if result == 'affected' or line.line_number in still_affected:
            has_affected = True
            note += ' (취약점이 있어 변경 필요)'
        elif result in ('unknown', 'not_evaluated') and line.line_number not in missing:
            note += ' (취약점 확인 못 함)'
        packages.append(f'- `{_format(line.normalized_name, line.extras, specifier, "")}`{note}')
    return '\n'.join([
        '## 의존성 기준',
        '',
        f'- Python {python_version}, 운영체제: {", ".join(platforms)}',
        '- 목록에 없는 패키지는 설치하기 전에 팀에 추가 요청을 올리고 승인을 받는다.',
        '- 아래 버전 조건을 임의로 바꾸지 않는다.' + (
            ' "취약점이 있어 변경 필요"로 표시한 패키지는 예외이며, 바꿀 버전을 팀에 추가 요청으로 올려 승인을 받는다.'
            if has_affected else ''),
        *([
            '- 이 목록은 바뀐 뒤에 아직 분석하지 않았다. 취약점 표시는 지난 분석의 결과이다.' if has_affected
            else '- 이 목록의 취약점은 아직 확인하지 않았다.'] if security is None else []),
        '- 이 목록은 안전이나 호환성을 보장하지 않는다.',
        '',
        '### 패키지',
        '',
        *(dict.fromkeys(packages) or ['- 없음']),
    ]) + '\n'
