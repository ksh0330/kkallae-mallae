import re

from django.core.exceptions import ValidationError

SUPPORTED_PLATFORMS = ('windows', 'macos', 'linux')
_PYTHON_VERSION = re.compile(r'(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}')


def validate_python_version(value):
    """3.11이 아니라 3.11.9처럼 세 자리 버전만 허용한다."""
    if not isinstance(value, str) or not _PYTHON_VERSION.fullmatch(value):
        raise ValidationError(
            'Python 버전은 3.11.9처럼 세 자리로 입력하세요.', code='invalid_python_version',
        )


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
