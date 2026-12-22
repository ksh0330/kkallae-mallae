"""대체 패키지 추천: 후보 계산과 API."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from analysis.tests.helpers import World, advisory, make_project, needs_uv
from packages.models import Package, PackageDependency, PackageVersion
from projects.models import DependencyFile, ProjectMember
from vulnerabilities.models import PackageVulnerability, Vulnerability

from .similarity import _index, find_similar, suggest

CRYPTO = 'Topic :: Security :: Cryptography'


def add_package(name, summary='', **values):
    values = {'latest_version': '1.0', 'osv_status': 'no_known_vulnerabilities', **values}
    return Package.objects.create(
        name=name, normalized_name=name, summary=summary, source_url='https://example.com',
        collected_at=timezone.now(), **values)


def add_vulnerability(package, *events, osv_id='GHSA-1', **values):
    vulnerability = Vulnerability.objects.create(
        osv_id=osv_id, alias_group_id=osv_id, modified_at=timezone.now(), collected_at=timezone.now(),
        source_url='https://example.com', **values)
    PackageVulnerability.objects.create(
        package=package, vulnerability=vulnerability,
        affected=advisory(osv_id, package.normalized_name, *events)['affected'])
    Package.objects.filter(pk=package.pk).update(osv_status='vulnerabilities_found')


def names(matches):
    return [match.name for match in matches]


class SimilarityTests(TestCase):
    def setUp(self):
        _index.cache_clear()  # 롤백 뒤에 pk와 시각이 같은 카탈로그가 다시 만들어질 수 있다
        self.jose = add_package('python-jose', 'JOSE implementation in Python', keywords='jose jwt json web token')
        self.jwt = add_package('pyjwt', 'JSON Web Token implementation in Python', keywords='jwt, token')
        for index in range(8):  # 흔한 단어의 가중치가 낮아지도록 채운다
            add_package(f'filler{index}', f'unrelated subject{index}')

    def test_similar_purpose_is_found_with_its_evidence(self):
        match = find_similar('python-jose')[0]
        self.assertEqual(match.name, 'pyjwt')
        self.assertTrue(0 < match.score <= 1)
        self.assertLessEqual({'jwt', 'token'}, set(match.shared))

    def test_one_shared_word_is_not_enough(self):
        add_package('alpha', 'HTTP for Humans')
        add_package('beta', 'Decorators for Humans')
        self.assertEqual(find_similar('alpha'), [])

    def test_specific_topic_counts_as_evidence_but_generic_topic_does_not(self):
        add_package('alpha', 'ciphers', classifiers=[CRYPTO])
        add_package('beta', 'ciphers', classifiers=[CRYPTO])
        add_package('gamma', 'ciphers', classifiers=['Topic :: Utilities'])
        self.assertEqual(names(find_similar('alpha')), ['beta'])
        self.assertIn('Security :: Cryptography', find_similar('alpha')[0].shared)

    def test_topics_alone_are_not_enough_and_popularity_breaks_ties(self):
        topics = [CRYPTO, 'Topic :: Security']
        add_package('alpha', 'ciphers', classifiers=topics)
        add_package('beta', 'passwords', classifiers=topics)
        add_package('gamma', 'ciphers', classifiers=topics, download_rank=9)
        add_package('omega', 'ciphers', classifiers=topics, download_rank=2)
        self.assertEqual(names(find_similar('alpha')), ['omega', 'gamma'])

    def test_same_project_extensions_and_dependencies_are_not_alternatives(self):
        same = {'summary': 'JSON Web Token', 'keywords': 'jwt token'}
        add_package('jose-binary', repository_url='https://github.com/a/jose', **same)
        Package.objects.filter(pk=self.jose.pk).update(repository_url='https://github.com/a/jose/')
        add_package('pyjwt-ext', **same)
        add_package('jose-core', **same)
        version = PackageVersion.objects.create(package=self.jose, version='1.0', yanked_status='none')
        PackageDependency.objects.create(package_version=version, requirement='jose-core', name='jose-core')
        self.assertEqual(names(find_similar('python-jose')), ['pyjwt'])

    def test_package_outside_the_catalog_needs_its_own_description(self):
        self.assertEqual(find_similar('new-jwt'), [])
        described = Package(summary='JSON Web Token for Python', keywords='jwt')
        self.assertIn('pyjwt', names(find_similar('new-jwt', described)))

    def test_catalog_changes_are_picked_up(self):
        find_similar('python-jose')
        add_package('joserfc', 'JSON Web Token', keywords='jose jwt')
        self.assertIn('joserfc', names(find_similar('python-jose')))

    def test_suggestions_skip_vulnerable_and_unconfirmed_packages(self):
        self.assertEqual([item['package'] for item in suggest('python-jose')], ['pyjwt'])
        self.assertEqual(set(suggest('python-jose')[0]), {'package', 'score'})
        add_vulnerability(self.jwt, ('introduced', '0'), ('fixed', '1.0'))
        self.assertEqual(len(suggest('python-jose')), 1)  # 최신 버전에서는 수정되었다
        add_vulnerability(self.jwt, ('introduced', '0'), osv_id='GHSA-2')
        self.assertEqual(suggest('python-jose'), [])
        Vulnerability.objects.all().delete()
        Package.objects.filter(pk=self.jwt.pk).update(osv_status='query_failed')
        self.assertEqual(suggest('python-jose'), [])


class AlternativesApiTests(APITestCase):
    url = '/api/packages/python-jose/alternatives/'

    def setUp(self):
        _index.cache_clear()  # 롤백 뒤에 pk와 시각이 같은 카탈로그가 다시 만들어질 수 있다
        self.project = make_project()
        self.client.force_authenticate(self.project.owner)
        add_package('python-jose', 'JOSE implementation', keywords='jose jwt json web token')
        self.jwt = add_package('pyjwt', 'JSON Web Token', keywords='jwt token', latest_version='2.0')
        for index in range(8):
            add_package(f'filler{index}', f'unrelated subject{index}')

    def assertError(self, response, status, code):
        self.assertEqual((response.status_code, response.json()['error']['code']), (status, code))

    def test_without_project(self):
        response = self.client.get('/api/packages/Python_Jose/alternatives/')
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual((body['package'], body['project']), ('python-jose', None))
        item = body['alternatives'][0]
        self.assertEqual(set(item), {
            'package', 'score', 'summary', 'version', 'latest_released_at', 'shared', 'security_status', 'environments'})
        self.assertEqual(
            (item['package'], item['version'], item['security_status'], item['environments']),
            ('pyjwt', '2.0', 'no_known_vulnerabilities', []))

    def test_vulnerable_latest_version_is_not_recommended(self):
        add_vulnerability(self.jwt, ('introduced', '0'))
        self.assertEqual(self.client.get(self.url).json()['alternatives'], [])

    def test_failed_lookup_is_shown_as_unknown(self):
        Package.objects.filter(pk=self.jwt.pk).update(osv_status='query_failed')
        self.assertEqual(self.client.get(self.url).json()['alternatives'][0]['security_status'], 'unknown')

    @needs_uv
    def test_project_combination_decides_version_and_order(self):
        # 최신 pyjwt는 프로젝트의 core와 맞지 않아 1.0이 선택된다. joserfc는 함께 설치되지 않는다.
        add_vulnerability(self.jwt, ('introduced', '0'), ('fixed', '2.0'))
        add_package('joserfc', 'JOSE implementation JSON web token', keywords='jose jwt json web token')
        add_package('jwcrypto', 'JSON Web Token', keywords='jwt')
        DependencyFile.objects.create(project=self.project, raw_content='python-jose==1.0\ncore==1.0\n')
        world = World({
            'core': {'1.0': [], '2.0': []}, 'python-jose': {'1.0': ['core>=9']},
            'pyjwt': {'1.0': [], '2.0': ['core>=2']}, 'joserfc': {'1.0': ['core>=2']}, 'jwcrypto': {'1.0': []},
        })
        with world.running():
            body = self.client.get(self.url, {'project': self.project.pk}).json()
        found = {item['package']: item for item in body['alternatives']}
        self.assertEqual(body['project'], self.project.pk)
        self.assertEqual([item['package'] for item in body['alternatives']], ['jwcrypto', 'pyjwt', 'joserfc'])
        self.assertEqual((found['pyjwt']['version'], found['pyjwt']['security_status']), ('1.0', 'affected'))
        self.assertEqual(
            [env['status'] for env in found['joserfc']['environments']], ['conflict', 'conflict'])
        self.assertEqual(found['jwcrypto']['environments'][0], {
            'python_version': '3.11.9', 'platform': 'windows', 'status': 'resolved'})

    @needs_uv
    def test_unreadable_lines_make_the_combination_unknown(self):
        DependencyFile.objects.create(project=self.project, raw_content='-r other.txt\n')
        with World({'pyjwt': {'2.0': []}}).running():
            body = self.client.get(self.url, {'project': self.project.pk}).json()
        self.assertEqual({env['status'] for env in body['alternatives'][0]['environments']}, {'unknown'})

    def test_permissions_and_errors(self):
        self.assertError(self.client.get('/api/packages/nope/alternatives/'), 404, 'NOT_FOUND')
        self.assertError(self.client.get(self.url, {'project': 'abc'}), 400, 'VALIDATION_ERROR')
        outsider = get_user_model().objects.create_user(username='other', email='other@example.com')
        self.client.force_authenticate(outsider)
        self.assertError(self.client.get(self.url, {'project': self.project.pk}), 404, 'NOT_FOUND')
        ProjectMember.objects.create(project=self.project, user=outsider)
        self.client.force_authenticate(None)
        self.assertError(self.client.get(self.url), 401, 'AUTHENTICATION_REQUIRED')
