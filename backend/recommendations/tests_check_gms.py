from io import StringIO
from unittest import mock

import requests
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, override_settings

KEY = 'test-only-key'
POST = 'recommendations.management.commands.check_gms.requests.post'


def reply(status=200, body=b'{"choices": [{"message": {"content": "ok"}}]}'):
    response = requests.Response()
    response.status_code = status
    response._content = body
    return response


@override_settings(GMS_API_KEY=KEY, GMS_API_BASE_URL='https://gms.test/v1/', GMS_MODEL='test-model')
class CheckGmsCommandTest(SimpleTestCase):
    def run_command(self, **post):
        """(출력, 오류 문구, post mock). 어느 쪽에도 키가 나오면 안 된다."""
        out, error = StringIO(), ''
        with mock.patch(POST, **post) as sent:
            try:
                call_command('check_gms', stdout=out)
            except CommandError as exc:
                error = str(exc)
        self.assertNotIn(KEY, out.getvalue() + error)
        return out.getvalue(), error, sent

    def test_success_sends_key_only_in_header(self):
        out, error, sent = self.run_command(return_value=reply())
        self.assertEqual(error, '')
        self.assertIn('test-model', out)
        self.assertEqual(sent.call_args.args, ('https://gms.test/v1/chat/completions',))
        self.assertEqual(sent.call_args.kwargs['headers'], {'Authorization': f'Bearer {KEY}'})
        self.assertNotIn(KEY, str(sent.call_args.kwargs['json']))

    def test_missing_values_are_named_and_nothing_is_sent(self):
        for name in ['GMS_API_KEY', 'GMS_API_BASE_URL', 'GMS_MODEL']:
            with self.subTest(name=name), override_settings(**{name: ' '}):
                _, error, sent = self.run_command()
                self.assertIn(name, error)
                sent.assert_not_called()

    @override_settings(GMS_API_BASE_URL='http://gms.test/v1')
    def test_key_is_not_sent_without_https(self):
        _, error, sent = self.run_command()
        self.assertIn('https://', error)
        sent.assert_not_called()

    def test_rejected_request_reports_status_and_hides_echoed_key(self):
        _, error, _ = self.run_command(return_value=reply(401, f'bad key {KEY}'.encode()))
        self.assertIn('HTTP 401', error)
        self.assertIn('***', error)

    def test_connection_errors_are_reported(self):
        for exc in [requests.Timeout(KEY), requests.ConnectionError(KEY)]:
            with self.subTest(type=type(exc).__name__):
                _, error, _ = self.run_command(side_effect=exc)
                self.assertIn(type(exc).__name__, error)

    def test_unexpected_or_empty_answers_are_failures(self):
        for body in [b'<html>', b'[]', b'{"choices": []}', b'{"choices": [{"message": {"content": ""}}]}',
                     b'{"choices": [{"message": {"content": null}}]}']:
            with self.subTest(body=body):
                out, error, _ = self.run_command(return_value=reply(body=body))
                self.assertEqual(out, '')
                self.assertTrue(error)
