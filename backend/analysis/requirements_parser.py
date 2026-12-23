"""requirements.txt를 줄 단위로 해석한다. 파일이나 패키지를 설치·실행하지 않는다.

한 줄의 오류가 나머지 줄의 분석을 막지 않도록 줄마다 input_status를 남긴다.
- valid: `==`로 고정된 버전. 취약점 조회 대상이다.
- version_not_pinned: 이름은 알 수 있으나 버전이 정해지지 않았다. 최신 버전으로 추정하지 않는다.
- unsupported: pip 옵션, URL, 로컬 경로
- parse_error: 해석할 수 없는 줄
"""

import re
from dataclasses import dataclass

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name

from packages.versions import parse_version

MAX_BYTES = 100 * 1024
MAX_LINES = 100

VALID = 'valid'
VERSION_NOT_PINNED = 'version_not_pinned'
UNSUPPORTED = 'unsupported'
PARSE_ERROR = 'parse_error'

# 저장할 컬럼 길이(ERD의 AnalysisItem). SQLite는 길이를 검사하지 않는다.
MAX_NAME, MAX_TEXT, MAX_VERSION = 200, 500, 100

# 앞뒤에 +를 두면 긴 공백에서 느려지므로 직전 문자만 확인한다.
_COMMENT = re.compile(r'(?<!\S)#.*', re.DOTALL)
_URL = re.compile(r'://\S*')
_ARCHIVES = ('.whl', '.zip', '.tar.gz', '.tgz', '.tar.bz2', '.tar.xz')


class RequirementsFileError(ValueError):
    """파일 전체를 분석할 수 없음."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class RequirementLine:
    line_number: int
    raw_line: str
    input_status: str
    package_name: str = ''
    normalized_name: str = ''
    extras: tuple = ()
    specifier: str = ''
    environment_marker: str = ''
    pinned_version: str = ''


def _mask_url(match):
    """URL의 계정 정보와 쿼리(토큰일 수 있음)를 가린다."""
    address, question, _ = match.group()[3:].partition('?')
    host, slash, path = address.partition('/')
    if '@' in host:
        host = '***@' + host.rpartition('@')[2]
    return f'://{host}{slash}{path}' + ('?***' if question else '')


def mask_urls(text):
    return _URL.sub(_mask_url, text)


def _logical_lines(content):
    """(시작 줄 번호, 원문, 이어 붙인 내용). 줄 끝의 역슬래시는 다음 줄로 이어진다."""
    physical = re.split(r'\r\n|\r|\n', content)
    if physical[-1] == '':
        physical.pop()
    if len(physical) > MAX_LINES:
        raise RequirementsFileError('too_many_lines', f'{MAX_LINES}줄 이하의 파일만 분석할 수 있습니다.')

    start, raw, parts = None, [], []
    for number, line in enumerate(physical, 1):
        if start is None:
            start = number
        raw.append(line)
        is_comment = line.lstrip().startswith('#')
        if line.endswith('\\') and not is_comment:
            parts.append(line[:-1])
            continue
        parts.append(' ' + line if is_comment else line)
        yield start, '\n'.join(raw), ''.join(parts)
        start, raw, parts = None, [], []
    if raw:
        yield start, '\n'.join(raw), ''.join(parts)


def _without_hashes(text):
    """--hash 옵션을 뗀 내용. 다른 옵션이 있으면 None."""
    tokens = text.split()
    first = next((i for i, token in enumerate(tokens) if token.startswith('--')), len(tokens))
    if any(not token.startswith('--hash=') for token in tokens[first:]):
        return None
    return ' '.join(tokens[:first])


def _is_url_or_path(text):
    target = text.partition(';')[0].strip()
    return (
        '/' in target or '\\' in target or target.startswith('.')
        or target.lower().endswith(_ARCHIVES)
    )


def _pinned_version(specifiers):
    if len(specifiers) != 1:
        return ''
    spec = next(iter(specifiers))
    return spec.version if spec.operator == '==' and parse_version(spec.version) else ''


def _parse(text):
    """RequirementLine의 줄 번호와 원문을 제외한 값."""
    if text.startswith('-'):
        return {'input_status': UNSUPPORTED}
    text = _without_hashes(text)
    if text is None or _is_url_or_path(text):
        return {'input_status': UNSUPPORTED}
    try:
        requirement = Requirement(text)
        marker = str(requirement.marker or '')
    except (InvalidRequirement, RecursionError):
        return {'input_status': PARSE_ERROR}
    if requirement.url:
        return {'input_status': UNSUPPORTED}

    specifier, pinned = str(requirement.specifier), _pinned_version(requirement.specifier)
    if (
        len(requirement.name) > MAX_NAME or max(len(specifier), len(marker)) > MAX_TEXT
        or len(pinned) > MAX_VERSION
    ):
        return {'input_status': PARSE_ERROR}
    return {
        'input_status': VALID if pinned else VERSION_NOT_PINNED,
        'package_name': requirement.name,
        'normalized_name': canonicalize_name(requirement.name),
        'extras': tuple(sorted(requirement.extras)),
        'specifier': specifier,
        'environment_marker': marker,
        'pinned_version': pinned,
    }


def parse_requirements(content):
    """RequirementLine 목록. 주석과 빈 줄은 결과에 넣지 않는다."""
    if len(content.encode('utf-8', 'replace')) > MAX_BYTES:
        raise RequirementsFileError('file_too_large', f'{MAX_BYTES // 1024}KB 이하의 파일만 분석할 수 있습니다.')
    lines = []
    for number, raw, joined in _logical_lines(content.removeprefix('\ufeff')):
        text = _COMMENT.sub('', joined).strip()
        if text:
            lines.append(RequirementLine(number, mask_urls(raw), **_parse(text)))
    return lines
