"""사용자가 가져온 AI 키. 이 요청을 처리하는 동안에만 메모리에 두고 DB, 로그, 응답에는 남기지 않는다.

브라우저가 AI를 부르는 요청에 헤더로 보내면 미들웨어가 꺼내 들고, 요청이 끝나면 버린다.
"""

import re
from contextvars import ContextVar
from dataclasses import dataclass, field

from django.http.request import split_domain_port
from django.views.decorators.debug import sensitive_variables
from rest_framework import status

from config.exceptions import AppAPIException

from .providers import PROVIDERS

_KEY = re.compile(r'[!-~]{8,400}')  # 공백과 제어 문자 없는 ASCII
_sent = ContextVar('own_ai_key', default=None)
_INSECURE = object()  # HTTPS가 아니어서 버린 키
LOCAL_HOSTS = {'localhost', '127.0.0.1', '[::1]'}


def _is_private(request):
    """키가 오는 길에서 새지 않는지. HTTPS이거나, 이 컴퓨터 안에서 프록시 없이 온 요청이다."""
    if request.is_secure():
        return True
    host = split_domain_port(request.META.get('HTTP_HOST') or request.META.get('SERVER_NAME', ''))[0]
    return host in LOCAL_HOSTS and not any(
        request.META.get(name) for name in ('HTTP_X_FORWARDED_FOR', 'HTTP_X_FORWARDED_PROTO', 'HTTP_FORWARDED'))


@dataclass(frozen=True)
class OwnKey:
    provider: str
    model: str
    key: str = field(repr=False)


class OwnKeyMiddleware:
    """키 헤더를 request.META에서 빼낸다. 오류 보고서가 요청 정보를 담아도 키가 들어가지 않는다."""

    def __init__(self, get_response):
        self.get_response = get_response

    @sensitive_variables()
    def __call__(self, request):
        key = request.META.pop('HTTP_X_AI_KEY', '').strip()
        provider = request.META.pop('HTTP_X_AI_PROVIDER', '').strip()
        model = request.META.pop('HTTP_X_AI_MODEL', '').strip()
        own = OwnKey(provider, model, key) if key else None
        token = _sent.set(_INSECURE if own and not _is_private(request) else own)
        try:
            return self.get_response(request)
        finally:
            _sent.reset(token)


def current():
    """이 요청에 실린 본인 키. 없으면 None, HTTPS가 아니거나 형식이 틀리면 400."""
    own = _sent.get()
    if own is None:
        return None
    if own is _INSECURE:
        raise AppAPIException(
            '본인 AI 키는 HTTPS 주소에서만 쓸 수 있습니다. 주소가 https://로 시작하는지 확인해 주세요.',
            code='AI_KEY_HTTPS', status_code=status.HTTP_400_BAD_REQUEST,
        )
    if own.provider not in PROVIDERS or own.model not in PROVIDERS[own.provider].models or not _KEY.fullmatch(own.key):
        raise AppAPIException(
            '저장한 AI 키 설정을 쓸 수 없습니다. 내 정보에서 키를 다시 등록해 주세요.',
            code='AI_KEY_INVALID', status_code=status.HTTP_400_BAD_REQUEST,
        )
    return own
