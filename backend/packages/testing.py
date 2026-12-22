"""테스트 전용: 네트워크 없이 외부 API 응답을 흉내 낸다. 재시도·해석 코드는 실제 코드를 쓴다."""

import json
from contextlib import contextmanager
from unittest.mock import patch

import requests

from . import external


def response(status=200, body=None):
    result = requests.Response()
    result.status_code = status
    result._content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return result


@contextmanager
def fake_api(handler):
    """handler(method, url, body)가 Response를 돌려주거나 예외를 던진다. 요청 URL 목록을 준다."""
    calls = []

    def request(method, url, json=None, timeout=None):
        calls.append(url)
        return handler(method, url, json)

    with patch.object(external.session, 'request', request), patch.object(external, 'RETRY_WAIT', 0):
        yield calls
