"""네트워크 없이 조합 계산을 시험한다. 작은 wheel을 만들어 실제 uv로 계산한다."""

import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model

from packages.testing import fake_api, response
from projects.services import create_project

from .. import resolver

needs_uv = skipUnless(resolver.uv_path(), 'uv가 설치되어 있지 않습니다.')
MODIFIED = '2026-01-01T00:00:00Z'


def make_project(username='owner', **values):
    user = get_user_model().objects.create_user(username=username, email=f'{username}@example.com')
    return create_project(user, **{
        'name': 'demo', 'python_version': '3.11.9', 'platforms': ['windows', 'macos'], **values})


def advisory(osv_id, name, *events):
    return {'id': osv_id, 'modified': MODIFIED, 'affected': [{
        'package': {'ecosystem': 'PyPI', 'name': name},
        'ranges': [{'type': 'ECOSYSTEM', 'events': [dict([event]) for event in events]}],
    }]}


class World:
    """catalog: {이름: {버전: [의존성]}}. PyPI, OSV, uv 색인이 같은 내용을 본다."""

    def __init__(self, catalog, advisories=(), uploaded='2020-01-01T00:00:00Z', without_wheel=()):
        self.catalog, self.uploaded, self.without_wheel = catalog, uploaded, without_wheel
        self.advisories = {record['id']: record for record in advisories}
        self.osv_down = self.pypi_down = False

    def _ids(self, name):
        return [
            {'id': key, 'modified': MODIFIED} for key, record in self.advisories.items()
            if record['affected'][0]['package']['name'] == name
        ]

    def __call__(self, method, url, body):
        if '/pypi/' in url:
            name = url.split('/')[-2]
            if self.pypi_down:
                return response(500, {})
            if name not in self.catalog:
                return response(404, {})
            files = [{'packagetype': 'bdist_wheel', 'yanked': False, 'upload_time_iso_8601': self.uploaded}]
            versions = self.catalog[name]
            return response(200, {
                'info': {'name': name, 'version': list(versions)[-1]}, 'releases': dict.fromkeys(versions, files)})
        if self.osv_down:
            return response(500, {})
        if method == 'GET':
            return response(200, self.advisories[url.rsplit('/', 1)[1]])
        # 버전 지정 조회는 비워 두어 로컬 판정만으로 찾는지 확인한다.
        return response(200, {'results': [
            {} if 'version' in query else {'vulns': self._ids(query['package']['name'])}
            for query in body['queries']
        ]})

    def _write_wheels(self, folder):
        for name, versions in self.catalog.items():
            for version, requires in versions.items():
                stem = f'{name.replace("-", "_")}-{version}'
                if name in self.without_wheel:
                    (folder / f'{stem}.tar.gz').write_bytes(b'')  # 내려받거나 빌드하면 실패하는 빈 파일
                    continue
                metadata = f'Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n'
                metadata += ''.join(f'Requires-Dist: {item}\n' for item in requires)
                with zipfile.ZipFile(folder / f'{stem}-py3-none-any.whl', 'w') as wheel:
                    wheel.writestr(f'{stem}.dist-info/METADATA', metadata)
                    wheel.writestr(
                        f'{stem}.dist-info/WHEEL', 'Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n')
                    wheel.writestr(f'{stem}.dist-info/RECORD', '')

    @contextmanager
    def running(self):
        with tempfile.TemporaryDirectory() as folder:
            self._write_wheels(Path(folder))
            index = ['--no-index', '--find-links', folder]
            with (
                fake_api(self) as calls, patch.object(resolver, '_index_options', lambda: index),
                patch.object(resolver, 'cache_folder', lambda: str(Path(folder) / 'cache')),
            ):
                yield calls
