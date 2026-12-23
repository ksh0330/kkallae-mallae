from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from projects.importers.pyproject import read_project_info
from projects.models import DependencyFile, Project
from projects.services import create_project
from projects.tests import make_user
from projects.validators import LAST_PATCH

VALUES = {'name': '여행 앱', 'python_version': '3.11.9', 'platforms': ['windows']}
VERDICT = {'verdict': 'pass', 'reasons': [], 'environments': [], 'resolved_version': '3.0.3'}


class ReadProjectInfoTests(SimpleTestCase):
    def last(self, minor):
        return f'{minor}.{LAST_PATCH[minor]}'

    def test_reads_project_table(self):
        self.assertEqual(read_project_info(
            '[project]\nname = "trip"\ndescription = "여행  일정"\nrequires-python = ">=3.11"\n'), {
            'name': 'trip', 'description': '여행 일정', 'python_version': self.last('3.11'), 'requires_python': '>=3.11'})

    def test_reads_poetry_table(self):
        info = read_project_info(
            '[tool.poetry]\nname = "trip"\ndescription = "일정"\n[tool.poetry.dependencies]\npython = "^3.12"\n')
        self.assertEqual((info['name'], info['description'], info['python_version']), ('trip', '일정', self.last('3.12')))

    def test_python_version_is_empty_when_it_cannot_be_chosen(self):
        for text in ('', '*', '<4', '>=3', '>=99', '아무 글', '3.x || 4'):
            with self.subTest(text=text):
                self.assertEqual(read_project_info(f'[project]\nrequires-python = "{text}"\n')['python_version'], '')
        self.assertEqual(read_project_info('[project]\nrequires-python = "==3.11.9"\n')['python_version'], '3.11.9')

    def test_missing_or_wrong_values_are_empty(self):
        for content in ('', '[project]\nname = 3\ndescription = ["a"]\n', '[tool.poetry.dependencies]\npython = {version = "3"}\n'):
            with self.subTest(content=content):
                self.assertEqual(set(read_project_info(content).values()), {''})


class ProjectKindTests(APITestCase):
    def setUp(self):
        self.user = make_user('owner')
        self.client.force_authenticate(self.user)

    def baseline(self, project, export_type='requirements'):
        return self.client.get(f'/api/projects/{project.pk}/baseline/', {'type': export_type})

    def test_kind_defaults_to_existing_and_can_change(self):
        body = self.client.post('/api/projects/', VALUES, format='json').json()
        self.assertEqual(body['kind'], 'existing')
        url = f'/api/projects/{body["id"]}/'
        self.assertEqual(self.client.patch(url, {'kind': 'new'}, format='json').json()['kind'], 'new')
        self.assertEqual(self.client.patch(url, {'kind': 'old'}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/projects/', {**VALUES, 'kind': 'new'}, format='json').json()['kind'], 'new')

    def test_new_project_gets_requirements_from_approved_packages(self):
        project = create_project(self.user, **VALUES, kind=Project.Kind.NEW)
        empty = self.baseline(project)
        self.assertEqual((empty.status_code, empty.json()['error']['code']), (404, 'NO_DEPENDENCY_FILE'))
        self.assertIn('승인', empty.json()['error']['message'])
        url = f'/api/projects/{project.pk}/package-requests/'
        for text in ('flask==3.0.3', 'requests==2.32.3'):
            with mock.patch('projects.package_requests.evaluate_request', return_value={**VERDICT}):
                request_id = self.client.post(url, {'raw_text': text, 'purpose': '화면'}, format='json').json()['id']
            self.assertEqual(self.client.patch(f'{url}{request_id}/', {'status': 'approved'}, format='json').status_code, 200)
        body = self.baseline(project).json()
        self.assertEqual((body['type'], body['filename']), ('requirements', 'requirements.txt'))
        self.assertEqual(body['content'], 'flask==3.0.3\nrequests==2.32.3\n')

    def test_several_files_are_merged(self):
        project = create_project(self.user, **VALUES)
        for name, content in [('requirements.txt', '# 메모\nflask==3.0.3\ngunicorn==22.0.0\n'),
                              ('dev.txt', 'flask==3.0.3\ngunicorn==20.1.0\n')]:
            DependencyFile.objects.create(project=project, name=name, raw_content=content)
        lines = self.baseline(project).json()['content'].splitlines()
        self.assertEqual(sorted(line for line in lines if not line.startswith('#')), [
            'flask==3.0.3', 'gunicorn==20.1.0', 'gunicorn==22.0.0'])
        self.assertIn('# 파일마다 버전 조건이 다른 패키지: gunicorn', lines)

    def test_pyproject_info(self):
        def send(name, content):
            return self.client.post('/api/projects/pyproject-info/', {'file': SimpleUploadedFile(name, content)})

        response = send('pyproject.toml', '[project]\nname = "trip"\ndescription = "일정"\n'.encode())
        self.assertEqual((response.status_code, response.json()), (200, {
            'name': 'trip', 'description': '일정', 'python_version': '', 'requires_python': ''}))
        for name, content in [('a.toml', b''), ('pyproject.toml', b'[project'), ('pyproject.toml', b'\xff\xfe'),
                              ('pyproject.toml', b'#' * (100 * 1024 + 1))]:
            with self.subTest(name=name, content=content[:10]):
                self.assertEqual(send(name, content).status_code, 400)
        self.assertFalse(Project.objects.exists())
        self.client.force_authenticate(None)
        self.assertEqual(send('pyproject.toml', b'[project]').status_code, 401)
