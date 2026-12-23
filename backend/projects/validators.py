import json
import re
from pathlib import Path

from django.core.exceptions import ValidationError

MAX_FILE_BYTES = 100 * 1024
MAX_LOCK_BYTES = 2 * 1024 * 1024  # lock 파일에는 해시와 다운로드 주소가 들어 있어 크다
MAX_FILE_LINES = 100
SUPPORTED_PLATFORMS = ('windows', 'macos', 'linux')
_PYTHON_VERSION = re.compile(r'(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}')
# python.org에 올라온 정식 버전. 새 Python이 나오면 python_versions.json의 숫자를 올린다.
_LAST_PATCH = json.loads(
    Path(__file__).with_name('python_versions.json').read_text(encoding='utf-8'))['last_patch']


def validate_python_version(value):
    """3.11이 아니라 3.11.9처럼 세 자리이고 실제로 나온 버전만 허용한다."""
    if not isinstance(value, str) or not _PYTHON_VERSION.fullmatch(value):
        raise ValidationError(
            'Python 버전은 3.11.9처럼 세 자리로 입력하세요.', code='invalid_python_version',
        )
    minor, _, patch = value.rpartition('.')
    if minor not in _LAST_PATCH:
        raise ValidationError(f'Python {value}은 없는 버전입니다.', code='unknown_python_version')
    if len(patch) > 3 or int(patch) > _LAST_PATCH[minor]:
        raise ValidationError(
            f'Python {value}은 없는 버전입니다. {minor}의 마지막 버전은 {minor}.{_LAST_PATCH[minor]}입니다.',
            code='unknown_python_version')


def validate_platforms(value):
    """지원하는 플랫폼이 중복 없이 1개 이상 있는 목록만 허용한다."""
    if not isinstance(value, list) or not value:
        raise ValidationError('플랫폼을 1개 이상 목록으로 입력하세요.', code='invalid_platforms')
    if any(item not in SUPPORTED_PLATFORMS for item in value):
        raise ValidationError(
            f'지원하는 플랫폼은 {", ".join(SUPPORTED_PLATFORMS)}입니다.', code='unsupported_platform',
        )
    if len(set(value)) != len(value):
        raise ValidationError('플랫폼이 중복되었습니다.', code='duplicate_platform')


def find_content_problem(content):
    """의존성 파일로 저장할 수 없는 내용이면 (메시지, 코드), 문제가 없으면 None."""
    if len(content.encode('utf-8')) > MAX_FILE_BYTES:
        return '파일은 100KB 이하여야 합니다.', 'file_too_large'
    if '\x00' in content:
        return '텍스트 파일만 올릴 수 있습니다.', 'invalid_text'
    if not content.strip():
        return '파일 내용이 비어 있습니다.', 'empty'
    if len(content.splitlines()) > MAX_FILE_LINES:
        return '파일은 100줄 이하여야 합니다.', 'too_many_lines'
    return None
