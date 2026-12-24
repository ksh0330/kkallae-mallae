import json
import logging
from datetime import datetime, timedelta
from unittest import mock

import requests
from django.core.cache import cache
from django.db import DatabaseError
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.utils import timezone
from django.views.debug import ExceptionReporter
from django.views.decorators.debug import sensitive_variables

from explanations.models import AIExplanation, OwnKeyUsage
from explanations.providers import PROVIDERS
from explanations.services import OWN_KEY_LIMIT
from projects.models import PackageRequest
from projects.tests import make_project, make_user
from projects.tests_api import ProjectAPITestCase

CALL = 'explanations.providers.requests.request'
GMS_CALL = 'explanations.gms.requests.post'
SECRET = 'sk-test-own-secret-1234'
ON = {
    'AI_EXPLANATION_ENABLED': True, 'AI_EXPLANATION_TIMEOUT_SECONDS': 30,
    'AI_EXPLANATION_USER_DAILY_LIMIT': 1, 'AI_EXPLANATION_DAILY_LIMIT': 1,
    'GMS_API_KEY': 'gms-key', 'GMS_API_BASE_URL': 'https://gms.test/v1', 'GMS_MODEL': 'gms-model',
}
IDEAS = '/api/ai/project-ideas/'
ANSWER = json.dumps({'ideas': [{'name': '장보기', 'description': '장 볼 것을 적는 서비스', 'features': [], 'packages': []}]})


def response(status=200, body=None):
    result = requests.Response()
    result.status_code = status
    result._content = json.dumps(body or {}).encode()
    return result


def answered(provider, text=ANSWER):
    if provider == 'anthropic':
        return response(body={'content': [{'type': 'thinking', 'thinking': ''}, {'type': 'text', 'text': text}]})
    return response(body={'choices': [{'message': {'content': text}}]})


def headers(provider, model=None, key=SECRET):
    return {
        'HTTP_X_AI_PROVIDER': provider, 'HTTP_X_AI_MODEL': model or PROVIDERS[provider].models[0],
        'HTTP_X_AI_KEY': key, 'HTTP_HOST': 'localhost',
    }


@override_settings(**ON)
class OwnKeyTest(ProjectAPITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()  # 연결 확인의 1분 제한을 테스트마다 처음부터 센다
        self.user = make_user('keyowner')
        self.client.force_authenticate(self.user)

    def ask(self, provider, text='장보기 서비스', **send):
        with mock.patch(CALL, **(send or {'return_value': answered(provider)})) as sent, mock.patch(GMS_CALL) as gms:
            result = self.client.post(IDEAS, {'text': text}, format='json', **headers(provider))
        gms.assert_not_called()
        self.assertNotIn(SECRET, result.content.decode())
        return result, sent

    def test_each_provider_is_called_at_its_fixed_address(self):
        expected = {
            'gms': (
                'https://gms.ssafy.io/gmsapi/api.openai.com/v1/chat/completions', 'Authorization', f'Bearer {SECRET}'),
            'openai': ('https://api.openai.com/v1/chat/completions', 'Authorization', f'Bearer {SECRET}'),
            'anthropic': ('https://api.anthropic.com/v1/messages', 'x-api-key', SECRET),
            'gemini': (
                'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
                'Authorization', f'Bearer {SECRET}'),
        }
        for provider, (url, header, value) in expected.items():
            with self.subTest(provider=provider):
                result, sent = self.ask(provider)
                self.assertEqual(result.status_code, 200, result.data)
                self.assertEqual(sent.call_args.args, ('POST', url))
                self.assertEqual(sent.call_args.kwargs['headers'][header], value)
                self.assertFalse(sent.call_args.kwargs['allow_redirects'])
                body = sent.call_args.kwargs['json']
                self.assertEqual(body['model'], PROVIDERS[provider].models[0])
                if provider == 'anthropic':
                    self.assertTrue(body['system'])
                    self.assertEqual([m['role'] for m in body['messages']], ['user'])
        self.assertEqual(AIExplanation.objects.filter(own_key=True).count(), 4)

    def test_answers_are_checked_the_same_way(self):
        for provider in PROVIDERS:
            with self.subTest(provider=provider):
                result, sent = self.ask(provider, return_value=answered(provider, '설명입니다'))
                self.assertEqual(result.data['error']['code'], 'AI_INVALID_RESPONSE')
                self.assertEqual(sent.call_count, 2)

    def test_explanation_has_the_same_format_for_every_provider(self):
        project = make_project(self.user)
        request = PackageRequest.objects.create(
            project=project, requester=self.user, requirement='flask==3.0.0', verdict='pass', verdict_detail={'reasons': []})
        good = {'conclusion': '알려진 문제를 찾지 못했습니다.', 'packages': [], 'cautions': [], 'next_steps': ['테스트하세요.']}
        bad = {**good, 'packages': [{'name': 'evil', 'from': '1.0', 'to': '2.0', 'reason': '바꾸세요.'}]}
        for provider in PROVIDERS:
            with self.subTest(provider=provider), mock.patch(
                    CALL, side_effect=[answered(provider, json.dumps(bad)), answered(provider, json.dumps(good))]) as sent:
                result = self.client.post(
                    '/api/ai/explanations/', {'target': 'package_request', 'id': request.pk}, format='json', **headers(provider))
                self.assertEqual((result.status_code, sent.call_count), (200, 2))
                self.assertEqual((result.data['conclusion'], result.data['packages']), (good['conclusion'], []))

    def test_own_key_does_not_use_or_need_the_daily_limit(self):
        for i in range(3):
            self.assertEqual(self.ask('openai', f'서비스 {i}')[0].status_code, 200)
        usage = self.client.get('/api/ai/usage/').data
        self.assertEqual((usage['used'], usage['remaining'], usage['is_service_full']), (0, 1, False))

    def test_short_time_limit_stays(self):
        for i in range(OWN_KEY_LIMIT):
            self.ask('openai', f'서비스 {i}')
        result, sent = self.ask('openai', '하나 더')
        self.assertEqual(result.data['error']['code'], 'AI_TOO_FAST')
        sent.assert_not_called()

    def test_works_without_gms(self):
        with self.settings(GMS_API_KEY=''):
            self.assertEqual(self.ask('gemini')[0].status_code, 200)

    def test_failures_have_plain_messages_and_leave_no_key(self):
        echo = {'error': {'message': f'Incorrect API key provided: {SECRET}'}}
        cases = [
            ({'return_value': response(401, echo)}, 'AI_KEY_INVALID'),
            ({'return_value': response(400, {'error': {'message': f'API key not valid {SECRET}'}})}, 'AI_KEY_INVALID'),
            ({'return_value': response(429, echo)}, 'AI_KEY_LIMIT'),
            ({'return_value': response(400, {'error': {'message': 'Your credit balance is too low'}})}, 'AI_KEY_LIMIT'),
            ({'return_value': response(404, echo)}, 'AI_KEY_MODEL'),
            ({'return_value': response(500, echo)}, 'AI_UNAVAILABLE'),
            ({'side_effect': requests.Timeout(SECRET)}, 'AI_TIMEOUT'),
            ({'side_effect': requests.exceptions.InvalidHeader(SECRET)}, 'AI_UNAVAILABLE'),
        ]
        records = []
        handler = logging.Handler()
        handler.emit = lambda record: records.append(logging.Formatter().format(record))
        logging.getLogger().addHandler(handler)
        request_logger = logging.getLogger('django.request')
        request_logger.addHandler(handler)
        try:
            for i, (send, code) in enumerate(cases):
                with self.subTest(code=code, i=i):
                    result, _ = self.ask('openai', f'서비스 {i}', **send)
                    # 401로 답하면 화면이 로그아웃하므로 쓰지 않는다.
                    self.assertEqual((result.status_code, result.data['error']['code']), (503, code))
        finally:
            logging.getLogger().removeHandler(handler)
            request_logger.removeHandler(handler)
        self.assertTrue(records)
        self.assertNotIn(SECRET, '\n'.join(records))
        self.assertNotIn(SECRET, json.dumps(list(AIExplanation.objects.values()), default=str))

    def test_header_is_removed_from_the_request(self):
        result, _ = self.ask('openai')
        self.assertNotIn('HTTP_X_AI_KEY', result.wsgi_request.META)

    def test_key_is_taken_only_over_https_or_on_this_computer(self):
        outside = {'HTTP_HOST': 'testserver'}
        cases = [
            ('밖에서 HTTP', outside, False),
            ('같은 공유기의 주소', {'HTTP_HOST': '192.168.0.5:8000'}, False),
            ('localhost로 시작하는 다른 주소', {'HTTP_HOST': 'localhost.evil.test'}, False),
            ('프록시를 거친 HTTP', {'HTTP_X_FORWARDED_FOR': '203.0.113.5'}, False),
            ('프록시 설정 없이 적은 HTTPS 표시', {**outside, 'HTTP_X_FORWARDED_PROTO': 'https'}, False),
            ('HTTPS', {**outside, 'wsgi.url_scheme': 'https'}, True),
            ('localhost', {'HTTP_HOST': 'localhost:8000'}, True),
            ('127.0.0.1', {'HTTP_HOST': '127.0.0.1:8000'}, True),
            ('IPv6', {'HTTP_HOST': '[::1]:8000'}, True),
        ]
        with self.settings(ALLOWED_HOSTS=['*']):
            for name, extra, allowed in cases:
                for path, body in [('/api/ai/key-check/', {}), (IDEAS, {'text': f'서비스 {name}'})]:
                    with self.subTest(name=name, path=path), mock.patch(CALL, return_value=answered('openai')) as sent, \
                            mock.patch(GMS_CALL) as gms:
                        result = self.client.post(path, body, format='json', **{**headers('openai'), **extra})
                    self.assertEqual(sent.called, allowed, name)
                    gms.assert_not_called()  # 하루 횟수를 대신 쓰지 않는다
                    if allowed:
                        self.assertEqual(result.status_code, 200)
                    else:
                        self.assertEqual((result.status_code, result.data['error']['code']), (400, 'AI_KEY_HTTPS'))
                        self.assertNotIn(SECRET, result.content.decode())

    @override_settings(SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO', 'https'), ALLOWED_HOSTS=['*'])
    def test_https_behind_the_hosting_proxy_is_accepted(self):
        for scheme, status in (('https', 200), ('http', 400)):
            with mock.patch(CALL, return_value=answered('openai')):
                result = self.client.post('/api/ai/key-check/', **{
                    **headers('openai'), 'HTTP_HOST': 'api.example.com', 'HTTP_X_FORWARDED_FOR': '203.0.113.5',
                    'HTTP_X_FORWARDED_PROTO': scheme})
            self.assertEqual(result.status_code, status)

    def test_unknown_provider_model_or_key_is_rejected_without_calling(self):
        for bad in [headers('openai', 'other-model'), {**headers('openai'), 'HTTP_X_AI_PROVIDER': 'evil'},
                    headers('openai', key='short')]:
            with mock.patch(CALL) as sent:
                result = self.client.post(IDEAS, {'text': '장보기 서비스'}, format='json', **bad)
            self.assertEqual((result.status_code, result.data['error']['code']), (400, 'AI_KEY_INVALID'))
            sent.assert_not_called()

    def test_without_a_key_gms_is_used(self):
        with mock.patch(CALL) as own, mock.patch(GMS_CALL, return_value=answered('openai')) as gms:
            result = self.client.post(IDEAS, {'text': '장보기 서비스'}, format='json')
        self.assertEqual(result.status_code, 200)
        own.assert_not_called()
        gms.assert_called_once()

    def test_calls_and_tokens_are_kept_by_day_without_the_key_or_question(self):
        used = {
            'openai': {'total_tokens': 120}, 'gemini': {'prompt_tokens': 30, 'completion_tokens': 5},
            'anthropic': {'input_tokens': 10, 'output_tokens': 7, 'cache_read_input_tokens': 3},
        }
        for provider, tokens in used.items():
            reply = answered(provider)
            reply._content = json.dumps({**reply.json(), 'usage': tokens}).encode()
            self.assertEqual(self.ask(provider, '비밀 질문', return_value=reply)[0].status_code, 200)
        self.ask('openai', '비밀 질문')  # 저장된 답을 다시 볼 때는 부르지 않는다
        own = self.client.get('/api/ai/usage/').data['own_key']
        self.assertEqual((own['requests_today'], own['tokens_today']), (3, 175))
        self.assertEqual({row['provider']: (row['requests'], row['tokens']) for row in own['days']},
                         {'openai': (1, 120), 'gemini': (1, 35), 'anthropic': (1, 20)})
        stored = str(list(OwnKeyUsage.objects.values()))
        self.assertNotIn(SECRET, stored)
        self.assertNotIn('비밀', stored)
        self.assertEqual({field.name for field in OwnKeyUsage._meta.fields},
                         {'id', 'user', 'date', 'provider', 'model', 'requests', 'tokens'})

    def test_failed_and_repeated_calls_are_counted_and_missing_tokens_are_unknown(self):
        self.ask('openai', return_value=response(500))
        own = self.client.get('/api/ai/usage/').data['own_key']
        self.assertEqual((own['requests_today'], own['tokens_today']), (1, None))
        bad = answered('openai', '설명입니다')
        bad._content = json.dumps({**bad.json(), 'usage': {'total_tokens': 40}}).encode()
        self.ask('openai', return_value=bad)
        own = self.client.get('/api/ai/usage/').data['own_key']
        self.assertEqual((own['requests_today'], own['tokens_today']), (3, 80))

    def test_strange_token_counts_do_not_break_the_answer(self):
        for i, usage in enumerate(['많음', {'total_tokens': -1}, {'total_tokens': '5'}, {'total_tokens': True}, None]):
            reply = answered('openai')
            reply._content = json.dumps({**reply.json(), 'usage': usage}).encode()
            self.assertEqual(self.ask('openai', f'서비스 {i}', return_value=reply)[0].status_code, 200)
        self.assertIsNone(OwnKeyUsage.objects.get().tokens)

    def test_answer_survives_when_the_record_cannot_be_saved(self):
        with mock.patch.object(OwnKeyUsage.objects, 'get_or_create', side_effect=DatabaseError(SECRET)), \
                self.assertLogs('explanations.services', 'ERROR') as logs:
            self.assertEqual(self.ask('openai')[0].status_code, 200)
        self.assertNotIn(SECRET, str(logs.output))

    def test_usage_shows_only_my_last_seven_days(self):
        today = timezone.localdate()
        for user, days in ((self.user, 0), (self.user, 6), (self.user, 7), (make_user('neighbour'), 0)):
            OwnKeyUsage.objects.create(
                user=user, date=today - timedelta(days=days), provider='openai', model='gpt-6-luna', requests=1, tokens=5)
        own = self.client.get('/api/ai/usage/').data['own_key']
        self.assertEqual([row['date'] for row in own['days']], [today, today - timedelta(days=6)])
        self.assertEqual((own['requests_today'], own['tokens_today']), (1, 5))

    def test_day_changes_at_midnight_in_seoul(self):
        for hour, moment in enumerate(('2026-12-23T14:59:59+00:00', '2026-12-23T15:00:00+00:00')):
            with mock.patch('django.utils.timezone.now', return_value=datetime.fromisoformat(moment)):
                self.ask('openai', f'서비스 {hour}')
                self.assertEqual(self.client.get('/api/ai/usage/').data['own_key']['requests_today'], 1)
        self.assertEqual(
            sorted(str(day) for day in OwnKeyUsage.objects.values_list('date', flat=True)), ['2026-12-23', '2026-12-24'])

    def test_connection_check(self):
        for provider in PROVIDERS:
            with self.subTest(provider=provider), mock.patch(CALL, return_value=response()) as sent:
                result = self.client.post('/api/ai/key-check/', **headers(provider))
                self.assertEqual(result.data, {'ok': True})
                if provider == 'gms':  # 모델 정보를 읽는 주소가 없다
                    self.assertEqual(sent.call_args.args[0], 'POST')
                    self.assertTrue(sent.call_args.args[1].endswith('/chat/completions'))
                    continue
                self.assertEqual(sent.call_args.args[0], 'GET')
                self.assertTrue(sent.call_args.args[1].endswith(f'/models/{PROVIDERS[provider].models[0]}'))
        for status, message, code in [
            (401, 'Invalid or expired GMS key', 'AI_KEY_INVALID'),
            (400, 'Model gpt-6-luna is not available in Model', 'AI_KEY_MODEL'),
        ]:
            with self.subTest(code=code), mock.patch(CALL, return_value=response(status, {'message': message})):
                result = self.client.post('/api/ai/key-check/', **headers('gms'))
                self.assertEqual(result.data['error']['code'], code)
        with mock.patch(CALL, return_value=response(401)):
            result = self.client.post('/api/ai/key-check/', **headers('openai'))
        self.assertEqual(result.data['error']['code'], 'AI_KEY_INVALID')
        self.assertEqual(AIExplanation.objects.count(), 0)

    def test_nothing_is_sent_when_ai_is_turned_off(self):
        with self.settings(AI_EXPLANATION_ENABLED=False), mock.patch(CALL) as sent, mock.patch(GMS_CALL) as gms:
            for path, body in [('/api/ai/key-check/', {}), (IDEAS, {'text': '장보기 서비스'})]:
                with self.subTest(path=path):
                    result = self.client.post(path, body, format='json', **headers('openai'))
                    self.assertEqual((result.status_code, result.data['error']['code']), (503, 'AI_DISABLED'))
            self.assertEqual(self.client.get('/api/ai/status/').data, {'enabled': False, 'own_key_enabled': False})
        sent.assert_not_called()
        gms.assert_not_called()

    def test_status_tells_that_an_own_key_works_without_gms(self):
        with self.settings(GMS_API_KEY=''):
            self.assertEqual(self.client.get('/api/ai/status/').data, {'enabled': False, 'own_key_enabled': True})
            usage = self.client.get('/api/ai/usage/').data
        self.assertEqual((usage['enabled'], usage['own_key_enabled']), (False, True))

    @override_settings(DEBUG=True)
    def test_unexpected_errors_do_not_show_the_key_in_debug_mode(self):
        def explode(*args, headers, **kwargs):
            leaked = dict(headers)  # 외부 라이브러리의 지역 변수에 키가 있는 상황
            raise RuntimeError(f'unexpected {leaked}')

        self.client.raise_request_exception = False
        for path in ['/api/ai/key-check/', IDEAS]:
            with self.subTest(path=path), mock.patch(CALL, side_effect=explode), \
                    self.assertLogs('explanations.gms', 'ERROR') as logs:
                result = self.client.post(path, {'text': '장보기 서비스'}, format='json', **headers('openai'))
            self.assertEqual((result.status_code, result.data['error']['code']), (503, 'AI_UNAVAILABLE'))
            self.assertNotIn(SECRET, result.content.decode() + '\n'.join(logs.output))

    @override_settings(DEBUG=True)
    def test_debug_error_page_has_no_key(self):
        self.client.raise_request_exception = False
        for provider in PROVIDERS:
            for path, broken in [('/api/ai/key-check/', 'explanations.views.own_key_failure'),
                                 (IDEAS, 'explanations.services._finish')]:
                with self.subTest(path=path, provider=provider), self.assertLogs('django.request', 'ERROR') as logs, \
                        mock.patch(CALL, return_value=response(401)), \
                        mock.patch(broken, side_effect=RuntimeError('boom')):
                    result = self.client.post(
                        path, {'text': f'장보기 {provider}'}, format='json', HTTP_ORIGIN='http://localhost:5173',
                        HTTP_ACCEPT='text/html', **headers(provider))
                page = result.content.decode()
                self.assertEqual(result.status_code, 500)
                self.assertIn('boom', page)
                self.assertIn('Local vars', page)  # 지역 변수까지 보여 주는 개발용 오류 화면이다.
                self.assertNotIn(SECRET, page)
                self.assertNotIn(SECRET, '\n'.join(logs.output))

    def test_browser_may_send_the_headers(self):
        result = self.client.options(
            IDEAS, HTTP_ORIGIN='http://localhost:5173', HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST')
        self.assertIn('x-ai-key', result['access-control-allow-headers'])


@override_settings(DEBUG=True)
class DebugReportTest(SimpleTestCase):
    """Django의 기본 설정은 DEBUG=True에서 sensitive_variables를 무시한다."""

    def report(self, request=None):
        @sensitive_variables()
        def fails(value):
            raise RuntimeError('boom')

        try:
            fails(SECRET[:-4] + SECRET[-4:])
        except RuntimeError as exc:
            reporter = ExceptionReporter(request, type(exc), exc, exc.__traceback__)
            return reporter.get_traceback_html() + reporter.get_traceback_text()

    def test_sensitive_values_are_hidden_in_debug_mode(self):
        self.assertNotIn(SECRET, self.report())

    def test_key_header_is_hidden_even_before_it_is_removed(self):
        self.assertNotIn(SECRET, self.report(RequestFactory().post('/', HTTP_X_AI_KEY=SECRET)))
