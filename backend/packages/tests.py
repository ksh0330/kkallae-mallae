import gzip
import json
import tempfile
import time
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import requests
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from vulnerabilities.models import PackageVulnerability, Vulnerability, VulnerabilityAlias

from .external import ExternalAPIError, request_json
from .models import Package, PackageDependency, PackageVersion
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


@override_settings(EXTERNAL_CACHE_SECONDS=60)
class ResponseCacheTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_success_is_reused_but_failure_and_404_are_not(self):
        with patch('packages.external.session.request') as sent, patch('packages.external.RETRY_WAIT', 0):
            sent.return_value = response(200, {'ok': 1})
            for _ in range(2):
                self.assertEqual(request_json('POST', 'https://example.com/q', body={'a': 1}), {'ok': 1})
            self.assertEqual(sent.call_count, 1)
            request_json('POST', 'https://example.com/q', body={'a': 2})
            self.assertEqual(sent.call_count, 2)

            sent.return_value = response(404, {})
            for _ in range(2):
                self.assertIsNone(request_json('GET', 'https://example.com/x', not_found_ok=True))
            self.assertEqual(sent.call_count, 4)

            sent.return_value = response(500, {})
            for _ in range(2):
                with self.assertRaises(ExternalAPIError):
                    request_json('GET', 'https://example.com/y')
            self.assertEqual(sent.call_count, 8)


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

    def test_swapped_neighbouring_characters(self):
        with patch('packages.popularity.TOP_LIST', Path('missing')):
            for name in ('reqeusts', 'erquests', 'requesst'):
                self.assertEqual(similar_popular_name(name), 'requests')
            for name in ('reqstues', 'rqeuesst', 'sxi'):  # 떨어진 글자, 두 번 변경된 것, 짧은 이름
                self.assertEqual(similar_popular_name(name), '')

    def test_package_in_the_top_list_is_not_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'top.json.gz')
            path.write_bytes(gzip.compress(json.dumps({'body': {'rows': [{'project': 'Requestz'}]}}).encode()))
            with patch('packages.popularity.TOP_LIST', path):
                self.assertEqual(similar_popular_name('requestz'), '')
                self.assertEqual(similar_popular_name('requestx'), 'requests')


class PackageApiTests(APITestCase):
    def add(self, name, **values):
        return Package.objects.create(**{
            'name': name, 'normalized_name': name.lower(), 'latest_version': '2.0', 'collected_at': timezone.now(),
            'source_url': 'https://example.com', 'osv_status': 'no_known_vulnerabilities', **values})

    def add_version(self, package, version, day, **values):
        return PackageVersion.objects.create(**{
            'package': package, 'version': version, 'normalized_version': normalize_version(version),
            'released_at': timezone.now() - timedelta(days=day), 'yanked_status': 'none', **values})

    def add_vulnerability(self, package, osv_id, group, fixed, **values):
        record = Vulnerability.objects.create(**{
            'osv_id': osv_id, 'alias_group_id': group, 'modified_at': timezone.now(),
            'collected_at': timezone.now(), 'source_url': 'https://example.com', **values})
        PackageVulnerability.objects.create(
            package=package, vulnerability=record, fixed_versions=[fixed],
            affected=[{'ranges': [{'type': 'ECOSYSTEM', 'events': [{'introduced': '0'}, {'fixed': fixed}]}]}])
        return record

    def names(self, **query):
        return [item['normalized_name'] for item in self.client.get('/api/packages/', query).json()['results']]

    def test_list_is_public_and_ordered_by_popularity(self):
        self.add('beta', download_rank=2)
        self.add('unranked')
        self.add('alpha', download_rank=1)
        self.client.credentials(HTTP_AUTHORIZATION='Token expired')  # 만료된 토큰이 있어도 공개 화면은 열린다
        body = self.client.get('/api/packages/').json()
        self.assertEqual((body['count'], body['next'], body['previous']), (3, None, None))
        self.assertEqual([item['normalized_name'] for item in body['results']], ['alpha', 'beta', 'unranked'])
        self.assertEqual(set(body['results'][0]), {
            'name', 'normalized_name', 'summary', 'latest_version', 'latest_released_at', 'download_rank',
            'osv_status', 'vulnerability_count', 'latest_vulnerability_count', 'clean_version'})

    def test_search_puts_name_matches_first(self):
        self.add('requests', download_rank=9)
        self.add('requests-oauthlib', download_rank=5)
        self.add('other', summary='HTTP requests for tests', download_rank=1)
        self.add('ruamel-yaml')
        self.assertEqual(self.names(q=' Requests '), ['requests', 'requests-oauthlib', 'other'])
        self.assertEqual(self.names(q='ruamel.YAML'), ['ruamel-yaml'])
        self.assertEqual(self.names(q='100%'), [])

    def test_pages(self):
        for index in range(21):
            self.add(f'p{index:02}', download_rank=index + 1)
        self.assertEqual(self.names(page=2), ['p20'])
        response = self.client.get('/api/packages/', {'page': 9})
        self.assertEqual((response.status_code, response.json()['error']['code']), (404, 'NOT_FOUND'))

    def test_vulnerability_count_merges_aliases_and_skips_withdrawn(self):
        package = self.add('web', osv_status='vulnerabilities_found')
        self.add_vulnerability(package, 'GHSA-1', 'g1', '1.5')
        self.add_vulnerability(package, 'PYSEC-1', 'g1', '1.5')
        self.add_vulnerability(package, 'GHSA-2', 'g2', '3.0', withdrawn_at=timezone.now())
        self.assertEqual(self.client.get('/api/packages/').json()['results'][0]['vulnerability_count'], 1)

    def test_latest_count_covers_only_the_latest_version(self):
        package = self.add('web', osv_status='vulnerabilities_found')  # 최신 버전은 2.0
        self.add_vulnerability(package, 'GHSA-1', 'g1', '3.0')
        self.add_vulnerability(package, 'PYSEC-1', 'g1', '3.0')
        self.add_vulnerability(package, 'GHSA-2', 'g2', '1.5')
        self.add_vulnerability(package, 'GHSA-3', 'g3', '3.0', withdrawn_at=timezone.now())
        fixed = self.add('fixed', osv_status='vulnerabilities_found')
        self.add_vulnerability(fixed, 'GHSA-4', 'g4', '1.5')
        self.add('clean')
        for query in ({}, {'q': 'web'}):
            body = self.client.get('/api/packages/', query).json()['results']
            web = next(item for item in body if item['name'] == 'web')
            self.assertEqual((web['vulnerability_count'], web['latest_vulnerability_count']), (2, 1))
        counts = {item['name']: item['latest_vulnerability_count'] for item in self.client.get('/api/packages/').json()['results']}
        self.assertEqual(counts, {'web': 1, 'fixed': 0, 'clean': 0})

    def test_clean_version_is_the_highest_release_without_known_vulnerabilities(self):
        package = self.add('web', osv_status='vulnerabilities_found')  # 최신 버전은 2.0
        for version, values in (('1.4', {}), ('1.6', {}), ('1.7', {'yanked_status': 'all'}), ('1.8rc1', {}), ('2.0', {})):
            self.add_version(package, version, 1, **values)
        self.add_vulnerability(package, 'GHSA-1', 'g1', '1.5')
        self.add_vulnerability(package, 'GHSA-2', 'g2', '3.0')
        self.assertEqual(self.client.get('/api/packages/web/').json()['clean_version'], '')  # 모든 버전이 해당
        PackageVulnerability.objects.filter(vulnerability_id='GHSA-2').update(
            affected=[{'ranges': [{'type': 'ECOSYSTEM', 'events': [{'introduced': '1.9'}, {'fixed': '3.0'}]}]}])
        self.assertEqual(self.client.get('/api/packages/web/').json()['clean_version'], '1.6')
        self.assertEqual(self.client.get('/api/packages/').json()['results'][0]['clean_version'], '1.6')

    def test_latest_count_is_null_when_unconfirmed(self):
        self.add('failed', osv_status='query_failed')
        self.add('waiting', osv_status='not_queried')
        self.add('no-version', latest_version='')
        unclear = self.add('unclear', osv_status='vulnerabilities_found')
        self.add_vulnerability(unclear, 'GHSA-1', 'g1', 'not a version')
        body = self.client.get('/api/packages/').json()['results']
        self.assertEqual({item['name']: item['latest_vulnerability_count'] for item in body}, dict.fromkeys(
            ['failed', 'waiting', 'no-version', 'unclear']))

    def test_latest_count_does_not_query_for_each_package(self):
        for index in range(3):
            self.add_vulnerability(self.add(f'p{index}'), f'GHSA-{index}', f'g{index}', '3.0')
        with self.assertNumQueries(4):  # 전체 개수, 목록, 취약점 연결, 취약한 패키지의 버전
            self.client.get('/api/packages/')

    def test_detail(self):
        package = self.add('Web', osv_status='vulnerabilities_found', project_urls={
            'Homepage': 'https://web.example', 'Bad': 'javascript:alert(1)'})
        latest = self.add_version(package, '2.0', 1, dependency_status='collected')
        self.add_version(package, '1.0', 9, yanked_status='all')
        PackageDependency.objects.create(package_version=latest, requirement='core>=1', name='core', is_extra=False)
        PackageDependency.objects.create(
            package_version=latest, requirement='extra; extra == "x"', name='extra', is_extra=True)
        old = self.add_vulnerability(package, 'GHSA-1', 'g1', '1.5', severity='HIGH', summary='old bug')
        VulnerabilityAlias.objects.create(vulnerability=old, alias='CVE-1')
        self.add_vulnerability(package, 'GHSA-2', 'g2', '3.0')
        body = self.client.get('/api/packages/WEB/').json()
        self.assertEqual((body['security_status'], body['project_urls']), (
            'affected', {'Homepage': 'https://web.example'}))
        self.assertEqual(
            [(v['version'], v['yanked_status'], v['security_status'], v['vulnerability_count'])
             for v in body['versions']],
            [('2.0', 'none', 'affected', 1), ('1.0', 'all', 'affected', 2)])
        self.assertEqual([item['name'] for item in body['dependencies']], ['core'])
        self.assertEqual(body['dependency_status'], 'collected')
        # 최신 버전에 해당하는 것을 먼저 보여준다.
        self.assertEqual([(v['osv_id'], v['affects_latest']) for v in body['vulnerabilities']], [
            ('GHSA-2', True), ('GHSA-1', False)])
        self.assertEqual(body['vulnerabilities'][1]['aliases'], ['CVE-1'])
        self.assertEqual(body['vulnerabilities'][1]['group_id'], 'g1')

    def test_unconfirmed_package_is_not_reported_as_clean(self):
        self.add_version(self.add('web', osv_status='query_failed'), '2.0', 1)
        body = self.client.get('/api/packages/web/').json()
        self.assertEqual((body['security_status'], body['versions'][0]['security_status']), ('unknown', 'unknown'))

    def test_missing_package(self):
        response = self.client.get('/api/packages/nope/')
        self.assertEqual((response.status_code, response.json()['error']['code']), (404, 'NOT_FOUND'))
