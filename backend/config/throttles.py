"""배포 서버의 요청 횟수 제한. 한 사람이 무료 한도(전송량, DB 용량)를 다 쓰지 못하게 한다.

어느 앱의 뷰도 고치지 않도록 요청 방식과 주소로 규칙을 고른다. 서버 메모리에 세므로 서버를 다시 켜면 처음부터 센다.
"""

import re
import time

from django.conf import settings
from django.core.cache import caches
from rest_framework.throttling import BaseThrottle

MINUTE, HOUR, DAY = 60, 3600, 86400

# (이름, 방식, 주소, 누구 것을 세는지, ((횟수, 초), ...)). who는 사람마다 센다. everyone은 모두 합쳐 센다.
RULES = [
    ('register', {'POST'}, r'^/api/accounts/register/$', 'who', ((10, HOUR),)),
    # 접속 주소를 꾸며도 가입이 무한정 늘지 않게 한다.
    ('register-all', {'POST'}, r'^/api/accounts/register/$', 'everyone', ((200, DAY),)),
    ('login', {'POST'}, r'^/api/accounts/login/$', 'who', ((20, MINUTE),)),
    # PyPI·OSV를 조회하고 조합을 계산하는 요청
    ('analysis', {'POST'},
     r'^/api/(projects/\d+/(analyses|recommendations/pins|package-requests(/\d+/(reevaluate|recommendation))?)'
     r'|analyses/\d+/apply)/$', 'who', ((10, MINUTE), (100, DAY))),
    ('analysis', {'GET'}, r'^/api/packages/[^/]+/alternatives/$', 'who', ((10, MINUTE), (100, DAY))),
    ('upload', {'POST'}, r'^/api/projects/(pyproject-info|\d+/dependency-files(/\d+/restore)?)/$', 'who',
     ((20, MINUTE), (100, DAY))),
    ('write', {'POST', 'PATCH'}, r'^/api/(community/|projects/(starters/)?$)', 'who', ((10, MINUTE), (200, DAY))),
    ('all', {'GET', 'POST', 'PUT', 'PATCH', 'DELETE'}, r'^/api/', 'who', ((180, MINUTE),)),
]
EXEMPT = '/api/health/'  # 호스팅의 상태 확인


def client_address(request):
    """요청을 보낸 접속 주소.

    Render 앞의 Cloudflare는 요청마다 다른 서버를 거쳐 X-Forwarded-For 전체가 매번 달라진다.
    Cloudflare가 직접 덮어쓰는 헤더를 쓴다. 그 헤더를 믿을 수 없는 곳에서는 CLIENT_ADDRESS_HEADER를 비워 둔다.
    """
    header = settings.CLIENT_ADDRESS_HEADER
    return (header and request.META.get(header)) or BaseThrottle().get_ident(request)


class RequestLimitThrottle(BaseThrottle):
    def allow_request(self, request, view):
        if not settings.REQUEST_LIMITS_ENABLED or request.path == EXEMPT:
            return True
        cache, now = caches['limits'], time.time()
        user = request.user
        who = f'user:{user.pk}' if user and user.is_authenticated else f'ip:{client_address(request)}'
        counted, waits = [], []
        for name, methods, path, scope, limits in RULES:
            if request.method not in methods or not re.match(path, request.path):
                continue
            for limit, window in limits:
                key = f'{name}:{window}:{who if scope == "who" else "*"}'.replace(' ', '')
                recent = [at for at in cache.get(key, []) if now - at < window]
                if len(recent) >= limit:
                    waits.append(recent[0] + window - now)
                counted.append((key, recent, window))
        if waits:
            self._wait = max(waits)
            return False
        for key, recent, window in counted:
            cache.set(key, [*recent, now], window)
        return True

    def wait(self):
        return self._wait
