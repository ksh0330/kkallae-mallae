from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from projects.models import DependencyFile, ProjectMember

from ..models import AnalysisRun
from ..serializers import unpinned_counts
from .helpers import World, advisory, make_project, needs_uv


class AnalysisApiTests(APITestCase):
    def setUp(self):
        self.project = make_project()
        self.owner = self.project.owner
        self.url = f'/api/projects/{self.project.pk}/analyses/'
        self.client.force_authenticate(self.owner)

    def user(self, name, member=False):
        user = get_user_model().objects.create_user(username=name, email=f'{name}@example.com')
        if member:
            ProjectMember.objects.create(project=self.project, user=user)
        return user

    def add_file(self, content='web==1.0', project=None):
        return DependencyFile.objects.create(project=project or self.project, raw_content=content)

    def assertError(self, response, status, code):
        self.assertEqual((response.status_code, response.json()['error']['code']), (status, code))

    @needs_uv
    def test_analysis_is_created_and_can_be_read(self):
        self.add_file()
        same = advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1'))
        records = [{**same, 'aliases': ['CVE-1']}, {**same, 'id': 'PYSEC-1', 'aliases': ['CVE-1']}]
        with World({'web': {'1.0': [], '1.1': []}}, records).running():
            created = self.client.post(self.url)
        self.assertEqual(created.status_code, 201)
        body = self.client.get(f'/api/analyses/{created.json()["id"]}/').json()
        self.assertEqual(created.json(), body)
        self.assertEqual((body['status'], body['project']['id']), ('completed', self.project.pk))
        self.assertEqual(body['summary'], {
            'items': 1, 'affected': 1, 'unknown': 0, 'not_evaluated': 0, 'no_known_vulnerabilities': 0,
            'unpinned': {'affected': 0, 'unknown': 0, 'no_known_vulnerabilities': 0},
            'transitive': {'affected': 0}})
        self.assertEqual([plan['strategy'] for plan in body['plans']], ['keep_major', 'resolve_all'])
        self.assertEqual((body['recommendation']['strategy'], body['recommendation']['title']), ('keep_major', '주 버전 유지'))
        findings = body['items'][0]['findings']
        self.assertEqual([f['osv_id'] for f in findings], ['GHSA-1', 'PYSEC-1'])
        # 별칭이 같은 레코드는 화면에서 한 취약점으로 묶는다.
        self.assertEqual({f['group_id'] for f in findings}, {'GHSA-1'})
        self.assertEqual(findings[0]['fixed_versions'], ['1.1'])

        listed = self.client.get(self.url).json()
        self.assertEqual([(run['id'], run['summary']) for run in listed], [(body['id'], body['summary'])])
        self.assertNotIn('items', listed[0])

    @needs_uv
    def test_package_written_twice_is_counted_once(self):
        self.add_file('web==1.0\nweb==1.0')
        with World({'web': {'1.0': []}}, [advisory('GHSA-1', 'web', ('introduced', '0'))]).running():
            body = self.client.post(self.url).json()
        self.assertEqual((len(body['items']), body['summary']['items'], body['summary']['affected']), (2, 1, 1))

    def test_latest_file_is_used_unless_one_is_chosen(self):
        first, latest = self.add_file('a==1'), self.add_file('b==1')
        with patch('analysis.views.run_analysis', side_effect=lambda project, files: AnalysisRun.objects.create(
                project=project, dependency_file=files.primary)):
            self.assertEqual(self.client.post(self.url).json()['dependency_file'], latest.pk)
            chosen = self.client.post(self.url, {'dependency_file': first.pk}, format='json')
        self.assertEqual(chosen.json()['dependency_file'], first.pk)

    def test_file_is_required_and_must_belong_to_the_project(self):
        self.assertError(self.client.post(self.url), 400, 'VALIDATION_ERROR')
        other = self.add_file(project=make_project('other'))
        for value in (other.pk, 'x', 99999):
            self.assertError(
                self.client.post(self.url, {'dependency_file': value}, format='json'), 400, 'VALIDATION_ERROR')
        self.assertFalse(AnalysisRun.objects.exists())

    def test_only_members_can_see_or_run(self):
        run = AnalysisRun.objects.create(project=self.project)
        detail = f'/api/analyses/{run.pk}/'
        self.client.force_authenticate(self.user('member', member=True))
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.client.force_authenticate(self.user('stranger'))
        for response in (self.client.get(self.url), self.client.post(self.url), self.client.get(detail),
                         self.client.get('/api/analyses/99999/')):
            self.assertError(response, 404, 'NOT_FOUND')
        self.client.force_authenticate(None)
        for response in (self.client.get(self.url), self.client.post(self.url), self.client.get(detail)):
            self.assertError(response, 401, 'AUTHENTICATION_REQUIRED')


class UnpinnedCountTests(SimpleTestCase):
    def test_each_line_is_counted_once_with_its_worst_result(self):
        run = AnalysisRun(unpinned=[
            {'line_number': 1, 'security_status': 'no_known_vulnerabilities'},
            {'line_number': 1, 'security_status': 'affected'},
            {'line_number': 2, 'security_status': 'unknown'},
            {'line_number': 3, 'security_status': 'no_known_vulnerabilities'},
        ])
        self.assertEqual(unpinned_counts(run), {'affected': 1, 'unknown': 1, 'no_known_vulnerabilities': 1})
