import json
import time

from django.core.files.uploadedfile import SimpleUploadedFile

from projects.importers import UnreadableFile, convert, max_bytes
from projects.services import mask_url_credentials
from projects.tests_api import ProjectAPITestCase
from projects.tests_importers import ImporterTestCase

KB, MB = 1024, 1024 * 1024
SECONDS = 10  # 느린 PC를 생각해 넉넉하게 잡는다
WHEEL = '{ url = "https://files.pythonhosted.org/packages/aa/' + 'c' * 60 + '.whl", hash = "sha256:' + 'd' * 64 + '" },\n'


class LockSizeAPITests(ProjectAPITestCase):
    LOCK = b'[[package]]\nname = "web"\nversion = "1.0"\ngroups = ["default"]\n'

    def upload(self, name, content, size):
        self.login(self.owner)
        file = SimpleUploadedFile(name, content + b'#' * (size - len(content)))
        return self.client.post(self.files, {'file': file}, format='multipart')

    def test_only_lock_files_may_be_larger(self):
        self.assertEqual(self.upload('pdm.lock', self.LOCK, 2 * MB).status_code, 201)
        response = self.upload('pdm.lock', self.LOCK, 2 * MB + 1)
        self.assert_error(response, 400, 'VALIDATION_ERROR', 'file')
        self.assertIn('2MB', str(response.data))
        for name in ['requirements.txt', 'pyproject.toml', 'environment.yml', 'Dockerfile', 'yarn.lock', 'lock.txt']:
            with self.subTest(name=name):
                response = self.upload(name, b'web==1.0\n', 100 * KB + 1)
                self.assert_error(response, 400, 'VALIDATION_ERROR', 'file')
                self.assertIn('100KB', str(response.data))

    def test_every_lock_format_is_included(self):
        for name in ['uv.lock', 'poetry.lock', 'Pipfile.lock', 'pylock.toml', 'pylock.dev.toml', 'pdm.lock']:
            self.assertEqual(max_bytes(name), 2 * MB)


class LockSpeedTests(ImporterTestCase):
    def assertQuick(self, name, content, code=None):
        self.assertLess(len(content), 2 * MB)
        started, found = time.monotonic(), None
        try:
            convert(name, mask_url_credentials(content))
        except UnreadableFile as exc:
            found = exc.code
        self.assertLess(time.monotonic() - started, SECONDS)
        self.assertEqual(found, code)

    def test_files_close_to_the_limit(self):
        package = '[[package]]\nname = "p{0}"\nversion = "1"\ngroups = ["main", "default"]\n'
        files = f'files = [\n{WHEEL * 110}]\n'
        self.assertQuick('poetry.lock', ''.join(package.format(n) + files for n in range(90)))
        self.assertQuick('pdm.lock', ''.join(package.format(n) + files for n in range(90)))
        self.assertQuick('pylock.toml', ''.join(
            f'[[packages]]\nname = "p{n}"\nversion = "1"\nwheels = [\n{WHEEL * 110}]\n' for n in range(90)))
        self.assertQuick('Pipfile.lock', json.dumps({'default': {
            f'p{n}': {'version': '==1', 'hashes': ['sha256:' + 'd' * 64] * 280} for n in range(90)}}))

    def test_too_many_packages_are_refused_early(self):
        count = 20000
        for name, package in [
            ('poetry.lock', '[[package]]\nname = "p{0}"\nversion = "1"\n[package.dependencies]\np1 = "*"\n'),
            ('pdm.lock', '[[package]]\nname = "p{0}"\nversion = "1"\n'),
            ('uv.lock', '[[package]]\nname = "p{0}"\nversion = "1"\n'),
            ('pylock.toml', '[[packages]]\nname = "p{0}"\nversion = "1"\nmarker = "\'g{0}\' in extras"\n'),
        ]:
            with self.subTest(name=name):
                self.assertQuick(name, ''.join(package.format(n) for n in range(count)), 'too_many_lines')
        self.assertQuick('Pipfile.lock', json.dumps(
            {'default': {f'p{n}': {'git': 'x'} for n in range(count)}}), 'too_many_lines')

    def test_most_expensive_conditions_that_are_accepted(self):
        self.assertQuick('pylock.toml', '[[packages]]\nname = "web"\nversion = "1"\n' + ''.join(
            f'[[packages]]\nname = "p{n}"\nversion = "1"\nmarker = "\'g{n}\' in extras and os_name != \'x{n}\'"\n' for n in range(2900)))

    def test_condition_that_cannot_be_compared_is_kept(self):
        converted = convert('pylock.toml', '[[packages]]\nname = "web"\nversion = "1"\n'
                            'marker = "\'dev\' in extras and os_name != \'5\'"\n')
        self.assertTrue(converted.lines[0].startswith('web==1'))
