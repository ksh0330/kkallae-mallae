"""두 담당의 코드를 이어서 확인한다: 업로드 → 분석 → 추가 요청 → 팀원 승인 → 재분석. 판정과 조합 계산은 실제 코드이다."""

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient, APITestCase

from projects.models import ProjectMember

from .helpers import World, advisory, make_project, needs_uv


@needs_uv
class WholeFlowTests(APITestCase):
    def setUp(self):
        self.project = make_project()
        self.base = f'/api/projects/{self.project.pk}/'
        self.owner = self.sign_in(self.project.owner)
        member = get_user_model().objects.create_user(username='member', email='member@example.com')
        ProjectMember.objects.create(project=self.project, user=member)
        self.member = self.sign_in(member)

    def sign_in(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def ok(self, response, status):
        self.assertEqual(response.status_code, status, response.content.decode())
        return response.json()

    def upload(self, text):
        file = SimpleUploadedFile('requirements.txt', text.encode(), content_type='text/plain')
        return self.ok(self.owner.post(f'{self.base}dependency-files/', {'file': file}, format='multipart'), 201)

    def request(self, text):
        return self.ok(self.owner.post(
            f'{self.base}package-requests/', {'raw_text': text, 'purpose': '로그인'}, format='json'), 201)

    def approve(self, item):
        return self.member.patch(
            f'{self.base}package-requests/{item["id"]}/', {'status': 'approved', 'decision_note': '확인'}, format='json')

    def test_from_upload_to_approved_package(self):
        world = World(
            {'web': {'1.0': [], '1.1': []}, 'login': {'1.0': ['web>=1'], '2.0': ['web>=1']}},
            [advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1'))])
        with world.running():
            self.upload('web==1.0\n')
            first = self.ok(self.owner.post(f'{self.base}analyses/', {}, format='json'), 201)
            self.assertEqual(first['summary']['affected'], 1)
            self.assertEqual(first['plans'][0]['changes'][0]['to'], '1.1')

            self.upload('web==1.1\n')
            item = self.request('pip install login==2.0')
            self.assertEqual((item['verdict'], item['status']), ('pass', 'pending'))
            self.ok(self.approve(item), 200)

            second = self.ok(self.member.post(f'{self.base}analyses/', {}, format='json'), 201)
        self.assertEqual(
            {row['normalized_name']: row['pinned_version'] for row in second['items']}, {'web': '1.1', 'login': '2.0'})
        self.assertEqual((second['summary']['affected'], second['previous_run']), (0, first['id']))
        self.assertEqual(second['status'], 'completed')

    def test_package_missing_from_pypi_cannot_be_approved(self):
        with World({'web': {'1.0': []}}).running():
            self.upload('web==1.0\n')
            item = self.request('no-such-package')
            self.assertEqual(item['verdict'], 'block')
            response = self.approve(item)
        self.assertGreaterEqual(response.status_code, 400)
        self.assertEqual(self.project.dependency_files.count(), 1)

    def test_outage_is_never_shown_as_pass(self):
        world = World({'web': {'1.0': []}, 'login': {'1.0': []}})
        with world.running():
            self.upload('web==1.0\n')
            world.osv_down = True
            self.assertEqual(self.request('login==1.0')['verdict'], 'unknown')
            run = self.ok(self.owner.post(f'{self.base}analyses/', {}, format='json'), 201)
        self.assertEqual((run['status'], run['summary']['no_known_vulnerabilities']), ('partial', 0))
