"""공통 DRF 예외 처리기 및 표준 오류 응답 포맷.

표준 응답 구조 (03_기술결정_API계약_변경기록 합의):
{
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "요청 값이 올바르지 않습니다.",
        "details": {}
    }
}
"""

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.db import DataError
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.views import exception_handler


class AppAPIException(exceptions.APIException):
    """도메인 및 외부 API(PyPI/OSV/GMS) 오류를 표준 포맷으로 반환하기 위한 기반 예외."""

    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_code = 'API_ERROR'
    default_detail = '요청을 처리하는 중 오류가 발생했습니다.'

    def __init__(self, message=None, *, code=None, details=None, status_code=None):
        if status_code is not None:
            self.status_code = status_code
        self.error_code = code or self.default_code
        self.error_message = message or str(self.default_detail)
        self.error_details = details if details is not None else {}
        super().__init__(detail=self.error_message, code=self.error_code)


def _normalize_details(data):
    if isinstance(data, dict):
        return data
    if isinstance(data, list):
        return {'non_field_errors': data}
    if data is None:
        return {}
    return {'detail': str(data)}


def custom_exception_handler(exc, context):
    # PostgreSQL은 SQLite와 달리 NUL 문자를 받지 않는다. 어느 입력에 있든 서버 오류가 아니라 잘못된 요청이다.
    if isinstance(exc, DataError) and 'NUL (0x00)' in str(exc):
        exc = exceptions.ValidationError('사용할 수 없는 문자가 있습니다.')
    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, AppAPIException):
        code = exc.error_code
        message = exc.error_message
        details = _normalize_details(exc.error_details)
    elif isinstance(exc, exceptions.ValidationError):
        code = 'VALIDATION_ERROR'
        message = '요청 값이 올바르지 않습니다.'
        details = _normalize_details(response.data)
    elif isinstance(exc, exceptions.NotAuthenticated):
        code = 'AUTHENTICATION_REQUIRED'
        message = '인증이 필요합니다.'
        details = {}
    elif isinstance(exc, exceptions.AuthenticationFailed):
        code = 'AUTHENTICATION_FAILED'
        message = str(exc.detail)
        details = {}
    elif isinstance(exc, (exceptions.PermissionDenied, DjangoPermissionDenied)):
        code = 'PERMISSION_DENIED'
        message = '접근 권한이 없습니다.'
        details = {}
    elif isinstance(exc, (exceptions.NotFound, Http404)):
        code = 'NOT_FOUND'
        message = '요청한 리소스를 찾을 수 없습니다.'
        details = {}
    elif isinstance(exc, exceptions.MethodNotAllowed):
        code = 'METHOD_NOT_ALLOWED'
        message = '허용되지 않은 HTTP 메서드입니다.'
        details = {}
    elif isinstance(exc, exceptions.ParseError):
        code = 'PARSE_ERROR'
        message = '요청 본문을 해석할 수 없습니다.'
        details = {}
    elif isinstance(exc, exceptions.Throttled):
        code = 'RATE_LIMITED'
        message = '요청 한도를 초과했습니다.'
        details = {}
    else:
        raw_code = exc.get_codes() if hasattr(exc, 'get_codes') else 'API_ERROR'
        code = raw_code.upper() if isinstance(raw_code, str) else 'API_ERROR'
        message = str(getattr(exc, 'detail', '요청을 처리할 수 없습니다.'))
        details = {}

    response.data = {
        'error': {
            'code': code,
            'message': message,
            'details': details,
        }
    }
    return response
