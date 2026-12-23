"""프로젝트 아이콘은 정해진 이름만 저장한다."""

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from projects.models import DependencyFile, Project
from projects.services import add_dependency_file, create_project


class ProjectIconTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(get_user_model().objects.create_user(
            username='icon', email='icon@example.com', password='icon-pass-2026'))

    def create(self, **values):
        body = {'name': 'p', 'python_version': '3.12.10', 'platforms': ['linux'], **values}
        return self.client.post('/api/projects/', body, format='json')

    def test_default_choose_and_change(self):
        self.assertEqual(self.create().data['icon'], 'folder')
        created = self.create(icon='book').data
        self.assertEqual(created['icon'], 'book')
        url = f'/api/projects/{created["id"]}/'
        self.assertEqual(self.client.patch(url, {'icon': 'plane'}, format='json').data['icon'], 'plane')
        self.assertEqual(self.client.get(url).data['icon'], 'plane')

    def test_unknown_name_is_rejected(self):
        self.assertEqual(self.create(icon='<svg>').status_code, 400)
        self.assertEqual(Project.objects.count(), 0)


class ConvertedFileDownloadTests(APITestCase):
    """Dockerfile은 사람이 고치므로, 변경되어야 할 줄을 파일 이름과 함께 알려 준다."""

    def test_edits_compare_with_the_uploaded_file(self):
        user = get_user_model().objects.create_user(
            username='edit', email='edit@example.com', password='edit-pass-2026')
        self.client.force_authenticate(user)
        project = create_project(user, name='p', python_version='3.12.10', platforms=['linux'])
        add_dependency_file(project, 'gunicorn==20.0.4\n', name='Dockerfile', format='Dockerfile')
        url = f'/api/projects/{project.pk}/baseline/?type=requirements'
        self.assertEqual(self.client.get(url).data['edits'], [])
        add_dependency_file(
            project, 'gunicorn==23.0.0\n', name='Dockerfile', format='Dockerfile', source=DependencyFile.Source.VERSION)
        data = self.client.get(url).data
        self.assertEqual(data['converted'], ['Dockerfile'])
        self.assertEqual(data['edits'], [{'file': 'Dockerfile', 'before': 'gunicorn==20.0.4', 'after': 'gunicorn==23.0.0'}])
