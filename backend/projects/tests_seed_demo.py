"""seed_demo 명령. PyPI와 OSV의 응답만 대신하고 판정과 조합 계산은 실제 코드이다."""

import os
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase
from rest_framework.test import APIClient

from analysis.models import AnalysisRun
from analysis.tests.helpers import World, advisory, needs_uv
from projects.management.commands.seed_demo import LEADER, MATE, PASSWORD_ENV, PROJECT, SAMPLES, TEAM
from projects.models import DependencyFile, PackageRequest, Project, ProjectMember

PASSWORD = 'stage-2026'
# 계정, 프로젝트, 팀원, 파일, 분석, 추가 요청
DONE = [6, 5, 20, 10, 5, 9]


@needs_uv
@patch.dict(os.environ, {PASSWORD_ENV: ''})
class SeedDemoTests(TestCase):
    def setUp(self):
        self.world = World({
            'djangorestframework': {'3.16.1': [], '3.18.0': []},
            'requests': {'2.28.0': [], '2.32.3': ['urllib3>=1.21'], '2.33.0': ['urllib3>=1.26']},
            'urllib3': {'1.26.5': [], '1.26.19': [], '2.8.0': []},
            'python-jose': {'3.5.0': []},
            'openpyxl': {'3.1.5': []}, 'python-dotenv': {'1.2.4': []}, 'schedule': {'1.2.2': []},
            'pyjwt': {'2.15.1': []}, 'httpx': {'0.29.0': []},
            'flask': {'2.2.2': [], '3.1.3': []}, 'jinja2': {'3.1.2': [], '3.1.6': []},
            'gunicorn': {'20.1.0': [], '22.0.0': []},
            'qrcode': {'8.2': []}, 'ecdsa': {'0.19.1': []}, 'markdown': {'3.10': []}, 'pyyaml': {'5.3': []}, 'werkzeug': {'2.2.2': [], '3.1.9': []},
        }, [
            advisory('GHSA-1', 'urllib3', ('introduced', '0'), ('fixed', '2.0')),
            advisory('GHSA-2', 'python-jose', ('introduced', '0')),
            advisory('GHSA-3', 'ecdsa', ('introduced', '0')), advisory('GHSA-4', 'pyyaml', ('introduced', '0'), ('fixed', '5.4')),
        ])

    def seed(self, **options):
        output = StringIO()
        with self.world.running():
            call_command('seed_demo', stdout=output, **options)
        return output.getvalue()

    def counts(self):
        return [model.objects.count() for model in (
            get_user_model(), Project, ProjectMember, DependencyFile, AnalysisRun, PackageRequest)]

    def login(self, email, password=PASSWORD):
        return APIClient().post('/api/accounts/login/', {'email': email, 'password': password}, format='json')

    def test_creates_everything_once(self):
        output = self.seed(password=PASSWORD)
        self.assertNotIn(PASSWORD, output)
        self.assertEqual(self.counts(), DONE)
        travel = Project.objects.get(name=PROJECT['name'])
        run, request = travel.analysis_runs.get(), travel.package_requests.get()
        self.assertEqual(run.status, 'completed')
        self.assertEqual(
            list(run.items.filter(security_status='affected').values_list('normalized_name', flat=True)), ['urllib3'])
        self.assertEqual((request.requester.email, request.status, request.verdict), (MATE[1], 'pending', 'review'))
        self.seed()  # 계정이 있으면 비밀번호 없이도 다시 실행할 수 있다
        self.assertEqual(self.counts(), DONE)

    def test_every_account_logs_in_with_email_and_see_the_project(self):
        with patch.dict(os.environ, {PASSWORD_ENV: PASSWORD}):
            self.seed()
        for _, email in TEAM:
            response = self.login(email)
            self.assertEqual(response.status_code, 200)
            client = APIClient()
            client.credentials(HTTP_AUTHORIZATION=f'Token {response.json()["token"]}')
            self.assertEqual(len(client.get('/api/projects/').json()), 5 if email == LEADER[1] else 3)
        self.seed(password='changed-2026')
        self.assertEqual(self.login(LEADER[1], 'changed-2026').status_code, 200)
        self.assertEqual(self.login(LEADER[1]).status_code, 401)

    def test_renames_the_two_accounts_made_before_the_team_grew(self):
        for username, email in (('시연팀장', LEADER[1]), ('시연팀원', MATE[1])):
            get_user_model().objects.create_user(username=username, email=email, password=PASSWORD)
        with self.assertRaises(CommandError):
            self.seed()  # 새 계정 4개의 비밀번호가 없다
        self.assertTrue(get_user_model().objects.filter(username='시연팀장').exists())
        self.seed(password=PASSWORD)
        self.assertEqual(self.counts(), DONE)
        self.assertEqual(
            list(get_user_model().objects.order_by('id').values_list('username', 'email')), list(TEAM))

    def test_swaps_the_names_of_the_leader_and_the_mate_made_before(self):
        self.seed(password=PASSWORD)
        user = get_user_model().objects
        leader, mate = user.get(email=LEADER[1]), user.get(email=MATE[1])
        # 역할을 바꾸기 전의 이름으로 되돌린다.
        user.filter(pk=mate.pk).update(username='임시')
        user.filter(pk=leader.pk).update(username=MATE[0])
        user.filter(pk=mate.pk).update(username=LEADER[0])
        mine = Project.objects.create(owner=leader, name='직접 만든 프로젝트', python_version='3.12.0', platforms=['macos'])
        self.seed()  # 비밀번호 없이도 이름만 맞춘다
        self.assertEqual(list(user.order_by('id').values_list('username', 'email')), list(TEAM))
        self.assertEqual(self.login(LEADER[1]).status_code, 200)
        self.assertEqual(Project.objects.get(name=PROJECT['name']).owner, leader)
        mine.refresh_from_db()
        self.assertEqual((mine.owner, mine.name), (leader, '직접 만든 프로젝트'))
        mine.delete()
        self.assertEqual(self.counts(), DONE)
        for request in PackageRequest.objects.exclude(status='pending'):
            self.assertNotEqual(request.requester, request.decided_by)

    def test_password_is_required_and_checked(self):
        for options in ({}, {'password': 'aaaa'}):
            with self.assertRaises(CommandError):
                self.seed(**options)
        self.assertEqual(self.counts(), [0] * 6)

    def test_does_not_take_over_other_accounts(self):
        for username, email in ((LEADER[0], 'real@example.com'), ('real', MATE[1])):
            with self.subTest(username=username):
                user = get_user_model().objects.create_user(username=username, email=email, password='original-1')
                with self.assertRaises(CommandError):
                    self.seed(password=PASSWORD)
                user.refresh_from_db()
                self.assertTrue(user.check_password('original-1'))
                self.assertEqual(self.counts(), [1, 0, 0, 0, 0, 0])
                user.delete()

    def test_failed_lookup_is_not_saved_and_the_next_run_continues(self):
        for source in ('osv_down', 'pypi_down'):
            setattr(self.world, source, True)
            with self.subTest(source=source), self.assertRaises(CommandError):
                self.seed(password=PASSWORD)
            setattr(self.world, source, False)
            self.assertEqual(self.counts(), [6, 1, 6, 1, 0, 0])
        self.seed()
        self.assertEqual(self.counts(), DONE)

    def test_failed_request_lookup_keeps_only_the_analysis(self):
        with patch('projects.package_requests.evaluate_request', side_effect=RuntimeError), self.assertLogs(
            'projects.package_requests', 'ERROR',
        ), self.assertRaises(CommandError):
            self.seed(password=PASSWORD)
        self.assertEqual(self.counts(), [6, 1, 6, 1, 1, 0])

    def test_reset_restores_only_the_sample_projects(self):
        self.seed(password=PASSWORD)
        leader = get_user_model().objects.get(email=LEADER[1])
        own = Project.objects.create(owner=leader, name=SAMPLES[1]['name'], python_version='3.12.10', platforms=['linux'])
        sample = Project.objects.exclude(pk=own.pk).get(name=SAMPLES[1]['name'])
        sample.package_requests.all().delete()
        travel = Project.objects.get(name=PROJECT['name'])
        self.seed(reset=True)
        self.assertEqual(set(Project.objects.filter(pk__in=[own.pk, travel.pk, sample.pk])), {own, travel})
        self.assertEqual(Project.objects.count(), 6)
        self.assertEqual(PackageRequest.objects.count(), 9)

    def test_reset_removes_samples_made_under_old_names(self):
        self.seed(password=PASSWORD)
        leader = get_user_model().objects.get(email=LEADER[1])
        make = dict(owner=leader, python_version='3.11.9', platforms=['linux'])
        old = Project.objects.create(
            name='이미지 변환 서버', description='requirements.txt와 Dockerfile을 함께 분석합니다.', **make)
        own = Project.objects.create(name='오래된 Flask 서비스', **make)
        self.seed(reset=True)
        self.assertEqual(set(Project.objects.filter(pk__in=[old.pk, own.pk])), {own})

    def test_renames_projects_made_with_the_old_prefix(self):
        self.seed(password=PASSWORD)
        for project in Project.objects.all():
            Project.objects.filter(pk=project.pk).update(name=f'[시연] {project.name}')
        ids = set(Project.objects.values_list('id', flat=True))
        self.seed()
        self.assertEqual(set(Project.objects.values_list('id', flat=True)), ids)
        self.assertFalse(Project.objects.filter(name__startswith='[시연]').exists())
