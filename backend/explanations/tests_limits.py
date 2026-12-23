import sqlite3
import tempfile
import threading
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock, skipUnless
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import SimpleTestCase, override_settings

from config.exceptions import AppAPIException
from explanations.models import AIExplanation
from explanations.services import _reserve, usage
from explanations.tests import ON
from projects.tests import make_user
from projects.tests_api import ProjectAPITestCase

SEOUL = ZoneInfo('Asia/Seoul')
MIDNIGHT = datetime(2026, 12, 24, tzinfo=SEOUL)
PRESSES, LIMIT = 8, 3


def at(moment):
    return mock.patch('django.utils.timezone.now', return_value=moment)


@override_settings(**{**ON, 'AI_EXPLANATION_USER_DAILY_LIMIT': 2, 'AI_EXPLANATION_DAILY_LIMIT': 3})
class DailyResetTest(ProjectAPITestCase):
    def reserve(self, moment, key, user=None):
        with at(moment):
            return _reserve(user or self.owner, key, '1', '')

    def test_all_uses_return_at_midnight_in_seoul(self):
        late = MIDNIGHT - timedelta(seconds=1)
        self.reserve(late, 'a')
        self.reserve(late, 'b')
        with self.assertRaises(AppAPIException) as caught:
            self.reserve(late, 'c')
        self.assertEqual(caught.exception.get_codes(), 'AI_LIMIT_EXCEEDED')
        self.assertIn('0시', str(caught.exception.detail))
        with at(late):
            before = usage(self.owner)
        self.assertEqual((before['used'], before['remaining'], before['resets_at']), (2, 0, MIDNIGHT))
        self.assertEqual(before['resets_at'].isoformat(), '2026-12-24T00:00:00+09:00')
        with at(MIDNIGHT):
            after = usage(self.owner)
        self.assertEqual((after['used'], after['remaining'], after['resets_at'], after['next_at']), (
            0, 2, MIDNIGHT + timedelta(days=1), None))
        self.assertIsNotNone(self.reserve(MIDNIGHT, 'c'))

    def test_service_limit_also_resets_at_midnight(self):
        late, mate = MIDNIGHT - timedelta(minutes=1), make_user('mate')
        for key, user in [('a', self.owner), ('b', self.owner), ('c', mate)]:
            self.reserve(late, key, user)
        with self.assertRaises(AppAPIException):
            self.reserve(late, 'd', mate)
        with at(late):
            self.assertTrue(usage(mate)['is_service_full'])
        with at(MIDNIGHT):
            self.assertFalse(usage(mate)['is_service_full'])
        self.assertIsNotNone(self.reserve(MIDNIGHT, 'd', mate))


@skipUnless(connection.vendor == 'sqlite', '로컬 DB의 잠금으로 확인하는 테스트')
@override_settings(AI_EXPLANATION_USER_DAILY_LIMIT=LIMIT, AI_EXPLANATION_DAILY_LIMIT=100)
class ConcurrentPressTest(SimpleTestCase):
    """메모리 DB는 잠금이 다르므로 테스트 DB를 파일로 복사해 스레드마다 따로 연결한다."""

    databases = {'default'}

    def test_pressing_at_once_never_exceeds_the_limit(self):
        connection.ensure_connection()
        results, barrier = [], threading.Barrier(PRESSES)

        def prepare():
            get_user_model().objects.create_user('presser', 'presser@example.com')
            connection.close()

        def press(key):
            try:
                user = get_user_model().objects.get(username='presser')
                barrier.wait(timeout=20)
                _reserve(user, key, '1', '')
                results.append('ok')
            except Exception as exc:
                results.append(exc.get_codes() if isinstance(exc, AppAPIException) else repr(exc))
            finally:
                connection.close()

        def count():
            results.append(AIExplanation.objects.count())
            connection.close()

        def run(*jobs):
            threads = [threading.Thread(target=job, args=args) for job, *args in jobs]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            path = str(Path(folder, 'test.sqlite3'))
            with closing(sqlite3.connect(path)) as copy:
                connection.connection.backup(copy)
            # 새 스레드의 연결만 이 이름을 읽는다. 지금 연결은 그대로다.
            with mock.patch.dict(connection.settings_dict, NAME=path):
                run((prepare,))
                run(*[(press, str(number)) for number in range(PRESSES)])
                run((count,))
        self.assertEqual(results.pop(), LIMIT)
        self.assertEqual(sorted(results), ['AI_LIMIT_EXCEEDED'] * (PRESSES - LIMIT) + ['ok'] * LIMIT)
