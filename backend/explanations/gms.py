"""GMS(OpenAI 호환 chat/completions) 호출. 키와 원본 오류는 예외에도 로그에도 남기지 않는다."""

import requests
from django.conf import settings


class GMSError(Exception):
    """code만 담는다. 원본 예외에는 요청 헤더나 응답 본문이 섞일 수 있다."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def is_configured():
    return bool(
        settings.GMS_API_KEY.strip() and settings.GMS_MODEL.strip()
        and settings.GMS_API_BASE_URL.strip().startswith('https://')
    )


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
