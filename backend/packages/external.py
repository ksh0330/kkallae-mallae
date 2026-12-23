"""PyPI·OSV 공통 요청. 실패를 빈 결과로 바꾸지 않고 항상 ExternalAPIError로 알린다."""

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from django.conf import settings
from django.core.cache import cache
from requests.adapters import HTTPAdapter

from config.exceptions import AppAPIException

TIMEOUT = 'timeout'
FAILED = 'failed'

ATTEMPTS = 2
RETRY_WAIT = 0.5
WORKERS = 8

session = requests.Session()
session.headers['User-Agent'] = 'python-dependency-analysis/1.0'
session.mount('https://', HTTPAdapter(pool_maxsize=WORKERS * 2))


class ExternalAPIError(AppAPIException):
    """외부 조회 실패. '없음'이나 '취약점 없음'으로 처리하면 안 된다."""

    status_code = 502
    default_code = 'EXTERNAL_API_ERROR'
    default_detail = '외부 데이터 조회에 실패했습니다.'

    def __init__(self, reason=FAILED, detail=''):
        self.reason = reason
        super().__init__(details={'reason': reason, 'detail': detail})


def _cache_key(method, url, body):
    raw = json.dumps([method, url, body], sort_keys=True)
    return 'external:' + hashlib.sha256(raw.encode()).hexdigest()


def request_json(method, url, *, body=None, not_found_ok=False, deadline=None):
    """JSON 객체를 돌려준다. not_found_ok이면 404는 None.

    deadline(time.monotonic 기준)이 지나면 요청하지 않는다. 일시적인 오류만 한 번 재시도한다.
    성공한 응답은 EXTERNAL_CACHE_SECONDS 동안 다시 쓴다. 실패와 404는 저장하지 않는다.
    """
    seconds = settings.EXTERNAL_CACHE_SECONDS
    key = _cache_key(method, url, body) if seconds > 0 else None
    if key and (saved := cache.get(key)) is not None:
        return saved
    error = ExternalAPIError(TIMEOUT, 'deadline')
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(RETRY_WAIT)
        timeout = settings.EXTERNAL_API_TIMEOUT_SECONDS
        if deadline is not None:
            timeout = min(timeout, deadline - time.monotonic())
            if timeout <= 0:
                break
        try:
            response = session.request(method, url, json=body, timeout=timeout)
        except requests.Timeout:
            error = ExternalAPIError(TIMEOUT)
            continue
        except requests.RequestException as exc:
            error = ExternalAPIError(FAILED, type(exc).__name__)
            continue
        status = response.status_code
        if status == 404 and not_found_ok:
            return None
        if status == 200:
            try:
                payload = response.json()
            except ValueError:
                raise ExternalAPIError(FAILED, 'invalid JSON') from None
            if not isinstance(payload, dict):
                raise ExternalAPIError(FAILED, 'unexpected response')
            if key:
                cache.set(key, payload, seconds)
            return payload
        error = ExternalAPIError(FAILED, f'HTTP {status}')
        if status != 429 and status < 500:
            break
    raise error


def fetch_all(function, keys):
    """{key: 결과 또는 ExternalAPIError}. 하나가 실패해도 나머지는 계속 조회한다."""
    def run(key):
        try:
            return function(key)
        except ExternalAPIError as exc:
            return exc

    keys = list(dict.fromkeys(keys))
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return dict(zip(keys, pool.map(run, keys)))
