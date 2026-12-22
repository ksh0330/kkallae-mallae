import gzip
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import requests
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from .external import ExternalAPIError, request_json
from .models import Package, PackageVersion
from .popularity import similar_popular_name
from .pypi import fetch_project
from .testing import fake_api, response
from .versions import normalize_version, parse_version


class VersionTests(SimpleTestCase):
    def test_equivalent_spellings_share_normalized_value(self):
        self.assertEqual(normalize_version('1.19'), normalize_version('1.19.0'))
        self.assertEqual(normalize_version('1.0-RC1'), normalize_version('1.0rc1'))

    def test_unparseable_version_is_not_guessed(self):
        for raw in ('2.6.0-cu124', '0.1-bulbasaur', '', None):
            self.assertIsNone(parse_version(raw))
            self.assertEqual(normalize_version(raw), '')


class PackageModelTests(TestCase):
    def setUp(self):
        self.package = Package.objects.create(
            name='Demo', normalized_name='demo', source_url='https://pypi.org/project/demo/',
            collected_at=timezone.now(),
        )

    def add(self, version):
        return PackageVersion.objects.create(
            package=self.package, version=version, normalized_version=normalize_version(version),
            yanked_status=PackageVersion.YankedStatus.NONE,
        )

    def test_equivalent_releases_can_coexist_but_same_spelling_cannot(self):
        self.add('1.19')
        self.add('1.19.0')
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.add('1.19')

    def test_defaults_do_not_claim_anything_was_checked(self):
        self.assertEqual(self.package.osv_status, 'not_queried')
        self.assertEqual(self.add('1.0').dependency_status, 'not_collected')


class RequestJsonTests(SimpleTestCase):
    def failure(self, handler, **options):
        with fake_api(handler) as calls, self.assertRaises(ExternalAPIError) as caught:
            request_json('GET', 'https://example.com/x', **options)
        return caught.exception, len(calls)

    def test_temporary_failure_is_retried_once(self):
        answers = [response(503), response(200, {'ok': 1})]
        with fake_api(lambda *_: answers.pop(0)):
            self.assertEqual(request_json('GET', 'https://example.com/x'), {'ok': 1})

    def test_timeout_and_other_failures_are_distinguished(self):
        def timeout(*_):
            raise requests.ReadTimeout()

        def refused(*_):
            raise requests.ConnectionError()

        error, calls = self.failure(timeout)
        self.assertEqual((error.reason, calls), ('timeout', 2))
        error, calls = self.failure(refused)
        self.assertEqual((error.reason, calls), ('failed', 2))

    def test_client_error_is_not_retried(self):
        error, calls = self.failure(lambda *_: response(400, {}))
        self.assertEqual((error.reason, calls), ('failed', 1))

    def test_not_found_is_none_only_when_allowed(self):
        with fake_api(lambda *_: response(404, {'message': 'Not Found'})):
            self.assertIsNone(request_json('GET', 'https://example.com/x', not_found_ok=True))
        self.assertEqual(self.failure(lambda *_: response(404, {}))[0].reason, 'failed')

    def test_body_that_is_not_a_json_object_is_a_failure(self):
        for body in (b'<html>', []):
            self.assertEqual(self.failure(lambda *_: response(200, body))[0].reason, 'failed')

    def test_no_request_after_the_deadline(self):
        error, calls = self.failure(lambda *_: response(200, {}), deadline=time.monotonic() - 1)
        self.assertEqual((error.reason, calls), ('timeout', 0))

    def test_uncaught_failure_becomes_a_standard_api_error(self):
        error, _ = self.failure(lambda *_: response(500, {}))
        self.assertEqual((error.status_code, error.error_code), (502, 'EXTERNAL_API_ERROR'))


def pypi_file(kind='bdist_wheel', yanked=False, uploaded='2026-01-02T00:00:00.000000Z', **extra):
    return {
        'packagetype': kind, 'yanked': yanked, 'yanked_reason': 'broken' if yanked else None,
        'upload_time_iso_8601': uploaded, 'requires_python': '>=3.9', **extra,
    }


class PypiLookupTests(SimpleTestCase):
    def fetch(self, releases, name='demo', version='2.0'):
        body = {'info': {'name': 'Demo', 'version': version}, 'releases': releases}
        with fake_api(lambda *_: response(200, body)) as calls:
            project = fetch_project(name)
        self.calls = calls
        return project

    def test_release_details(self):
        project = self.fetch({
            '1.0': [pypi_file(uploaded='2026-01-03T00:00:00Z'), pypi_file('sdist')],
            '2.0': [pypi_file('sdist', yanked=True)],
        }, name='De_mo')
        self.assertEqual(self.calls, ['https://pypi.org/pypi/de-mo/json'])
        self.assertEqual((project.name, project.latest_version), ('Demo', '2.0'))
        first, second = project.find('1.0'), project.find('2.0')
        self.assertEqual(first.released_at.isoformat(), '2026-01-02T00:00:00+00:00')
        self.assertEqual((first.requires_python, first.yanked_status, first.has_wheel), ('>=3.9', 'none', True))
        self.assertEqual((second.yanked_status, second.yanked_reason, second.has_wheel), ('all', 'broken', False))

    def test_partial_yank_and_release_without_files(self):
        project = self.fetch({'1.0': [pypi_file(), pypi_file(yanked=True)], '2.0': []})
        self.assertEqual(project.find('1.0').yanked_status, 'partial')
        empty = project.find('2.0')
        self.assertEqual((empty.yanked_status, empty.released_at, empty.has_wheel), ('no_files', None, False))

    def test_equivalent_spelling_is_found_and_prefers_the_one_with_files(self):
        project = self.fetch({'1.19': [], '1.19.0': [pypi_file()]})
        self.assertEqual(project.find('1.19').version, '1.19')
        self.assertEqual(project.find('1.19.0.0').version, '1.19.0')
        self.assertIsNone(project.find('1.20'))

    def test_missing_package_is_none_but_failure_is_an_error(self):
        with fake_api(lambda *_: response(404, {'message': 'Not Found'})):
            self.assertIsNone(fetch_project('demo'))
        for bad in (response(500, {}), response(200, {}), response(200, {'info': {'name': 'x'}, 'releases': []})):
            with fake_api(lambda *_: bad), self.assertRaises(ExternalAPIError):
                fetch_project('demo')


class SimilarNameTests(TestCase):
    def setUp(self):
        for rank, name in enumerate(['requests', 'urllib3', 'six'], 1):
            Package.objects.create(
                name=name, normalized_name=name, download_rank=rank, source_url='https://pypi.org/',
                collected_at=timezone.now())

    def test_one_character_difference(self):
        with patch('packages.popularity.TOP_LIST', Path('missing')):
            for name in ('request', 'requestss', 'reqvests'):
                self.assertEqual(similar_popular_name(name), 'requests')
            for name in ('requests', 'reqests-x', 'flask', 'siz'):  # 짧은 이름은 우연히 겹치기 쉽다
                self.assertEqual(similar_popular_name(name), '')

    def test_package_in_the_top_list_is_not_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'top.json.gz')
            path.write_bytes(gzip.compress(json.dumps({'body': {'rows': [{'project': 'Requestz'}]}}).encode()))
            with patch('packages.popularity.TOP_LIST', path):
                self.assertEqual(similar_popular_name('requestz'), '')
                self.assertEqual(similar_popular_name('requestx'), 'requests')
