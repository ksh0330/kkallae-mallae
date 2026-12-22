"""GMS 설정이 실제로 동작하는지 짧은 요청 한 번으로 확인한다. 키 값은 출력하지 않는다."""

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

TIMEOUT_SECONDS = 30
REQUIRED = ('GMS_API_KEY', 'GMS_API_BASE_URL', 'GMS_MODEL')


class Command(BaseCommand):
    help = '.env의 GMS 설정을 검사하고 짧은 요청을 한 번 보낸다(GMS 사용량이 조금 차감된다).'

    def handle(self, *args, **options):
        values = {name: getattr(settings, name).strip() for name in REQUIRED}
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise CommandError(f'.env에 값이 없습니다: {", ".join(missing)}')

        key = values['GMS_API_KEY']
        url = f'{values["GMS_API_BASE_URL"].rstrip("/")}/chat/completions'
        if not url.startswith('https://'):
            raise CommandError('GMS_API_BASE_URL은 https://로 시작해야 합니다.')
        try:
            response = requests.post(
                url,
                headers={'Authorization': f'Bearer {key}'},
                json={
                    'model': values['GMS_MODEL'],
                    'messages': [{'role': 'user', 'content': '"확인"이라고만 답하세요.'}],
                },
                timeout=TIMEOUT_SECONDS,
                allow_redirects=False,
            )
        except (requests.RequestException, ValueError) as exc:
            # 예외 문구에 요청 헤더가 섞일 수 있어 종류만 알린다.
            raise CommandError(f'GMS에 연결하지 못했습니다: {type(exc).__name__}') from None

        if response.status_code != 200:
            detail = response.text.replace(key, '***')[:300]
            raise CommandError(f'GMS가 요청을 거절했습니다(HTTP {response.status_code}): {detail}')
        try:
            answer = response.json()['choices'][0]['message']['content']
        except (ValueError, KeyError, IndexError, TypeError):
            raise CommandError('GMS 응답 형식이 예상과 다릅니다. GMS_API_BASE_URL을 확인하세요.') from None
        if not isinstance(answer, str) or not answer.strip():
            raise CommandError('GMS가 빈 답변을 보냈습니다.')
        self.stdout.write(self.style.SUCCESS(f'GMS 연결 성공 (모델: {values["GMS_MODEL"]})'))
