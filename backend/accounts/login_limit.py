"""로그인 실패 횟수 제한. 비밀번호를 계속 바꿔 가며 넣는 것을 늦춘다.

서버 메모리에 세므로 서버를 다시 켜면 처음부터 센다.
"""

import hashlib
import time

from django.core.cache import cache
from rest_framework import status
from rest_framework.throttling import BaseThrottle

from config.exceptions import AppAPIException

MAX_FAILURES = 10
WINDOW_SECONDS = 300


def _key(request, username):
    # 같은 접속 주소와 사용자명끼리만 센다. 다른 곳에서 틀린 횟수로 계정 주인이 막히지 않게 한다.
    raw = f'{BaseThrottle().get_ident(request)}\n{username.lower()}'
    return 'login-failures:' + hashlib.sha256(raw.encode()).hexdigest()


def _recent(key):
    now = time.time()
    return [at for at in cache.get(key, []) if now - at < WINDOW_SECONDS]


def check(request, username):
    if len(_recent(_key(request, username))) >= MAX_FAILURES:
        raise AppAPIException(
            '로그인에 여러 번 실패했습니다. 5분 뒤에 다시 시도해 주세요.',
            code='RATE_LIMITED', status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )


def record_failure(request, username):
    key = _key(request, username)
    cache.set(key, [*_recent(key), time.time()], WINDOW_SECONDS)


def reset(request, username):
    cache.delete(_key(request, username))
