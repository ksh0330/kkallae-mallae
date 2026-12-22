import tempfile
import threading
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.db import connection
from django.db.utils import ConnectionHandler
from django.test import SimpleTestCase

WRITERS = 8


@skipUnless(connection.vendor == 'sqlite', 'SQLite의 잠금 설정을 확인하는 테스트')
class ConcurrentWriteTests(SimpleTestCase):
    """테스트 DB는 메모리에 있어 잠금이 다르므로, 같은 설정의 파일 DB로 확인한다."""

    databases = {'default'}

    def test_transactions_that_read_before_writing_wait_for_each_other(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            config = {**settings.DATABASES['default'], 'NAME': str(Path(folder, 'test.sqlite3'))}
            handler = ConnectionHandler({'default': config})
            with handler['default'].cursor() as cursor:
                cursor.execute('CREATE TABLE counter (value INTEGER)')
                cursor.execute('INSERT INTO counter VALUES (0)')
            handler['default'].close()

            errors, barrier = [], threading.Barrier(WRITERS)

            def increase():
                connection = handler['default']  # 스레드마다 다른 연결
                try:
                    barrier.wait()
                    connection.set_autocommit(False, force_begin_transaction_with_broken_autocommit=True)
                    with connection.cursor() as cursor:
                        value = cursor.execute('SELECT value FROM counter').fetchone()[0]
                        cursor.execute('UPDATE counter SET value = %s', [value + 1])
                    connection.commit()
                except Exception as exc:
                    errors.append(exc)
                finally:
                    connection.close()

            threads = [threading.Thread(target=increase) for _ in range(WRITERS)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

            with handler['default'].cursor() as cursor:
                value = cursor.execute('SELECT value FROM counter').fetchone()[0]
            handler['default'].close()
        self.assertEqual(errors, [])
        self.assertEqual(value, WRITERS)
