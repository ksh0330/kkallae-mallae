import gzip
import json
from pathlib import Path

from django.test import SimpleTestCase
from django.utils import timezone

from packages.models import Package
from projects.serializers import ProjectSerializer
from projects.starters import _load, package_names
from projects.tests_api import ProjectAPITestCase

URL = '/api/projects/starters/'


def make_package(name, **values):
    return Package.objects.create(
        name=name, normalized_name=name.lower(), source_url=f'https://pypi.org/pypi/{name}/json',
        collected_at=timezone.now(), **values)


class StarterDataTest(SimpleTestCase):
    def test_every_package_is_in_the_submitted_catalog(self):
        path = Path(__file__).resolve().parents[1] / 'packages' / 'fixtures' / 'catalog.json.gz'
        with gzip.open(path, 'rt', encoding='utf-8') as file:
            names = {row['fields']['normalized_name'] for row in json.load(file) if row['model'] == 'packages.package'}
        self.assertEqual([name for name in package_names() if name not in names], [])

    def test_examples_fit_the_project_form(self):
        data = _load()
        for group in [data['projects'], data['purposes']]:
            self.assertEqual(len({item['id'] for item in group}), len(group))
        for item in data['projects']:
            with self.subTest(item=item['id']):
                description = '\n'.join([item['description'], *item['features']])
                serializer = ProjectSerializer(data={
                    'name': item['name'], 'description': description, 'python_version': '3.12.10',
                    'platforms': ['windows']})
                self.assertTrue(serializer.is_valid(), serializer.errors)
                self.assertGreaterEqual(len(item['packages']), 3)


class StarterAPITest(ProjectAPITestCase):
    def test_returns_only_packages_in_the_catalog(self):
        make_package('Django', summary='web', latest_version='6.1.4')
        self.client.force_authenticate(self.owner)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual((len(response.data['projects']), len(response.data['purposes'])), (10, 14))
        web = next(group for group in response.data['purposes'] if group['id'] == 'web')
        self.assertEqual(web['packages'], [{
            'name': 'Django', 'normalized_name': 'django', 'summary': 'web', 'latest_version': '6.1.4',
            'reason': '로그인과 관리자 화면까지 갖춘 웹사이트 만들기'}])

    def test_requires_login(self):
        self.assertEqual(self.client.get(URL).status_code, 401)
