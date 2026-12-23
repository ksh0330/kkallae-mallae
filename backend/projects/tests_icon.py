"""프로젝트 아이콘은 정해진 이름만 저장한다."""

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from projects.models import Project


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
