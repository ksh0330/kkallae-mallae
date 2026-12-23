"""배포 설정 검사. 설정은 시작할 때 한 번 읽으므로 환경 변수를 바꾼 새 프로세스에서 확인한다."""

import json
import os
import subprocess
import sys
from unittest import skipUnless

from django.conf import settings
from django.db import DataError, connection
from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from config.exceptions import custom_exception_handler

SCRIPT = '''
import json
from django.conf import settings
names = ["DEBUG", "ALLOWED_HOSTS", "CORS_ALLOWED_ORIGINS", "SECURE_SSL_REDIRECT", "SESSION_COOKIE_SECURE",
         "SECURE_PROXY_SSL_HEADER", "MIDDLEWARE"]
print(json.dumps({**{name: getattr(settings, name) for name in names},
                  "ENGINE": settings.DATABASES["default"]["ENGINE"]}))
'''
DEPLOY = {
    'DJANGO_DEBUG': 'False', 'DJANGO_SECRET_KEY': 'test-only', 'DJANGO_ALLOWED_HOSTS': 'api.example.com',
    'CORS_ALLOWED_ORIGINS': 'https://web.example.com', 'RENDER_EXTERNAL_HOSTNAME': '', 'DATABASE_URL': '',
}


def load_settings(**changes):
    # 빈 값도 넘겨야 개발자의 .env가 대신 쓰이지 않는다.
    env = {**os.environ, **DEPLOY, **changes, 'DJANGO_SETTINGS_MODULE': 'config.settings', 'PYTHONUTF8': '1'}
    return subprocess.run(
        [sys.executable, '-c', SCRIPT], cwd=settings.BASE_DIR, env=env, capture_output=True, text=True,
        encoding='utf-8', timeout=60)


class DeploySettingsTests(SimpleTestCase):
    def values(self, **changes):
        done = load_settings(**changes)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_deploy_mode_uses_https_and_only_the_given_addresses(self):
        values = self.values(RENDER_EXTERNAL_HOSTNAME='x.onrender.com')
        self.assertIs(values['DEBUG'], False)
        self.assertEqual(values['ALLOWED_HOSTS'], ['api.example.com', 'x.onrender.com'])
        self.assertEqual(values['CORS_ALLOWED_ORIGINS'], ['https://web.example.com'])
        self.assertTrue(values['SECURE_SSL_REDIRECT'] and values['SESSION_COOKIE_SECURE'])
        self.assertEqual(values['SECURE_PROXY_SSL_HEADER'], ['HTTP_X_FORWARDED_PROTO', 'https'])
        self.assertIn('whitenoise.middleware.WhiteNoiseMiddleware', values['MIDDLEWARE'])

    def test_local_mode_needs_no_deploy_package_or_https(self):
        values = self.values(DJANGO_DEBUG='True', DJANGO_SECRET_KEY='')
        self.assertIs(values['SECURE_SSL_REDIRECT'], False)
        self.assertIsNone(values['SECURE_PROXY_SSL_HEADER'])
        self.assertNotIn('whitenoise.middleware.WhiteNoiseMiddleware', values['MIDDLEWARE'])
        self.assertEqual(values['ENGINE'], 'django.db.backends.sqlite3')

    def test_deploy_mode_refuses_a_missing_or_published_secret_key(self):
        for key in ['', 'change-me']:
            with self.subTest(key=key):
                done = load_settings(DJANGO_SECRET_KEY=key)
                self.assertNotEqual(done.returncode, 0)
                self.assertIn('DJANGO_SECRET_KEY', done.stderr)


class NulCharacterTests(APITestCase):
    def test_database_refusal_becomes_a_validation_error(self):
        error = DataError('PostgreSQL text fields cannot contain NUL (0x00) bytes')
        response = custom_exception_handler(error, {})
        self.assertEqual((response.status_code, response.data['error']['code']), (400, 'VALIDATION_ERROR'))
        self.assertIsNone(custom_exception_handler(DataError('value too long'), {}))

    @skipUnless(connection.vendor == 'postgresql', 'SQLite는 NUL 문자를 받는다')
    def test_urls_with_nul_are_refused(self):
        for url in ['/api/packages/?q=a%00b', '/api/packages/a%00b/', '/api/community/posts/?package=a%00b']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 400)
