"""본인 키로 GMS, OpenAI, Anthropic, Gemini를 부른다. 주소는 각 회사의 공식 주소로 고정한다.

모델 이름과 요청 형식은 각 회사의 공식 문서에서 2026-12-23에 확인했다(docs/own-ai-key.md).
GMS는 2026-12-24에 직접 호출해 되는 모델만 넣었다.
키와 원본 오류는 예외에도 로그에도 남기지 않는다.
"""

from dataclasses import dataclass

import requests
from django.conf import settings
from django.views.decorators.debug import sensitive_variables

from .gms import GMSError, keeps_secrets

ANTHROPIC_VERSION = '2026-10-21'
MAX_TOKENS = 8000  # Anthropic은 필수 값이고 생각하는 토큰까지 포함한다.
CHECK_TIMEOUT_SECONDS = 10


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    models: tuple


# 화면의 목록(frontend/src/api/aiKey.js)과 같아야 한다.
PROVIDERS = {
    'gms': Provider('GMS', 'https://gms.ssafy.io/gmsapi/api.openai.com/v1', (
        'gpt-6-luna', 'gpt-6-sol', 'gpt-6.1-sol', 'gpt-6-astra')),
    'openai': Provider('OpenAI', 'https://api.openai.com/v1', ('gpt-6-luna', 'gpt-6.2-sol', 'gpt-6.3-astra')),
    'anthropic': Provider(
        'Claude', 'https://api.anthropic.com/v1', ('claude-haiku-5-5', 'claude-sonnet-5-6', 'claude-opus-5-6')),
    'gemini': Provider(
        'Gemini', 'https://generativelanguage.googleapis.com/v1beta/openai',
        ('gemini-3.5-flash-lite', 'gemini-3.8-flash', 'gemini-4-carbon')),
}


@sensitive_variables()
def _headers(own):
    if own.provider == 'anthropic':
        return {'x-api-key': own.key, 'anthropic-version': ANTHROPIC_VERSION}
    return {'Authorization': f'Bearer {own.key}'}


@sensitive_variables()
def _failure(provider, response):
    """응답 본문은 종류를 가리는 데만 보고 버린다."""
    code = response.status_code
    body = response.text[:2000].lower()
    if code == 402 or 'credit balance' in body or 'insufficient_quota' in body:
        return 'quota'
    # Gemini와 Anthropic은 키나 결제 문제를 400으로 보내기도 한다.
    if code in (401, 403) or (code == 400 and ('api key' in body or 'api_key' in body)):
        return 'auth'
    if code == 429:
        return 'quota'
    # GMS는 쓸 수 없는 모델을 400으로 알린다.
    if code == 404 or (provider == 'gms' and code == 400 and 'is not available' in body):
        return 'model'
    return f'http_{code}'


@sensitive_variables()
def _send(method, own, path, *, timeout, **kwargs):
    provider = PROVIDERS[own.provider]
    try:
        response = requests.request(
            method, f'{provider.base_url}{path}', headers=_headers(own), timeout=timeout, allow_redirects=False,
            **kwargs,
        )
    except requests.Timeout:
        raise GMSError('timeout') from None
    except (requests.RequestException, ValueError):
        raise GMSError('connection') from None
    if response.status_code != 200:
        raise GMSError(_failure(own.provider, response))
    return response


def _count(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 10**9 else None


def _tokens(provider, data):
    """응답에 적힌 토큰 수. 없거나 알 수 없는 모양이면 None."""
    usage = data.get('usage') if isinstance(data, dict) else None
    if not isinstance(usage, dict):
        return None
    if provider != 'anthropic' and _count(usage.get('total_tokens')) is not None:
        return usage['total_tokens']
    names = (
        ('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')
        if provider == 'anthropic' else ('prompt_tokens', 'completion_tokens'))
    counts = [count for name in names if (count := _count(usage.get(name))) is not None]
    return sum(counts) if counts else None


@keeps_secrets
@sensitive_variables()
def complete(own, messages, on_tokens=lambda tokens: None):
    """gms.complete와 같이 답 글을 돌려주고, 실패하면 GMSError를 낸다.

    답을 쓸 수 없어도 요금은 나가므로, 응답을 받으면 답을 읽기 전에 on_tokens에 토큰 수를 알린다.
    """
    timeout = settings.AI_EXPLANATION_TIMEOUT_SECONDS
    if own.provider == 'anthropic':
        body = {
            'model': own.model, 'max_tokens': MAX_TOKENS, 'output_config': {'effort': 'low'},
            'system': '\n\n'.join(m['content'] for m in messages if m['role'] == 'system'),
            'messages': [m for m in messages if m['role'] != 'system'],
        }
        response = _send('POST', own, '/messages', timeout=timeout, json=body)
    else:
        body = {'model': own.model, 'messages': messages}
        if own.provider in ('gms', 'openai'):
            body['reasoning_effort'] = 'low'
        response = _send('POST', own, '/chat/completions', timeout=timeout, json=body)
    try:
        data = response.json()
        on_tokens(_tokens(own.provider, data))
        if own.provider == 'anthropic':
            if data.get('stop_reason') == 'refusal':
                raise GMSError('empty')
            answer = ''.join(block['text'] for block in data['content'] if block['type'] == 'text')
        else:
            answer = data['choices'][0]['message']['content']
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise GMSError('bad_format') from None
    if not isinstance(answer, str) or not answer.strip():
        raise GMSError('empty')
    return answer


@keeps_secrets
@sensitive_variables()
def check(own):
    """키로 고른 모델을 볼 수 있는지 확인한다. 답을 만들지 않아 비용이 들지 않고, 남은 잔액은 알 수 없다.

    GMS에는 모델 정보를 읽는 주소가 없어 아주 짧은 질문을 한 번 보낸다. 사용량이 조금 든다.
    """
    if own.provider == 'gms':
        body = {'model': own.model, 'messages': [{'role': 'user', 'content': 'Reply OK'}], 'reasoning_effort': 'low'}
        _send('POST', own, '/chat/completions', timeout=CHECK_TIMEOUT_SECONDS, json=body)
        return
    _send('GET', own, f'/models/{own.model}', timeout=CHECK_TIMEOUT_SECONDS)
