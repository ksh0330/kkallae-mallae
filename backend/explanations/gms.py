"""GMS(OpenAI 호환 chat/completions) 호출. 키와 원본 오류는 예외에도 로그에도 남기지 않는다."""

import logging
from functools import wraps

import requests
from django.conf import settings
from django.views.decorators.debug import sensitive_variables

logger = logging.getLogger(__name__)


class GMSError(Exception):
    """code만 담는다. 원본 예외에는 요청 헤더나 응답 본문이 섞일 수 있다."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def keeps_secrets(call):
    """예상하지 못한 오류도 종류만 남기고 GMSError로 바꾼다.

    원본 오류의 traceback에는 키가 든 헤더를 지역 변수로 가진 requests의 코드가 남아, 오류 화면에 보일 수 있다.
    """
    @wraps(call)
    @sensitive_variables()
    def wrapper(*args, **kwargs):
        try:
            return call(*args, **kwargs)
        except GMSError:
            raise
        except Exception as exc:
            logger.error('AI를 부르다 예상하지 못한 오류: %s', type(exc).__name__)
            raise GMSError('internal') from None
    return wrapper


def is_configured():
    return bool(
        settings.GMS_API_KEY.strip() and settings.GMS_MODEL.strip()
        and settings.GMS_API_BASE_URL.strip().startswith('https://')
    )


@keeps_secrets
@sensitive_variables()
def complete(messages):
    body = {'model': settings.GMS_MODEL.strip(), 'messages': messages}
    if settings.GMS_REASONING_EFFORT.strip():
        body['reasoning_effort'] = settings.GMS_REASONING_EFFORT.strip()
    try:
        response = requests.post(
            f'{settings.GMS_API_BASE_URL.strip().rstrip("/")}/chat/completions',
            headers={'Authorization': f'Bearer {settings.GMS_API_KEY.strip()}'},
            json=body,
            timeout=settings.AI_EXPLANATION_TIMEOUT_SECONDS,
            allow_redirects=False,
        )
    except requests.Timeout:
        raise GMSError('timeout') from None
    except (requests.RequestException, ValueError):
        raise GMSError('connection') from None
    if response.status_code != 200:
        raise GMSError(f'http_{response.status_code}')
    try:
        answer = response.json()['choices'][0]['message']['content']
    except (ValueError, KeyError, IndexError, TypeError):
        raise GMSError('bad_format') from None
    if not isinstance(answer, str) or not answer.strip():
        raise GMSError('empty')
    return answer
