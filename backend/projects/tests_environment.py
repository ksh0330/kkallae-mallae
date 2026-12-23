from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from analysis.models import AnalysisRun
from projects.models import DependencyFile
from projects.tests_api import LIST, VALID, ProjectAPITestCase
from projects.validators import validate_python_version


class PythonVersionTest(SimpleTestCase):
    def test_accepts_released_versions(self):
        for value in ['2.7.18', '3.8.20', '3.11.0', '3.11.9', '3.12.9', '3.15.0']:
            with self.subTest(value=value):
                validate_python_version(value)

    def test_rejects_versions_that_do_not_exist(self):
        for value in ['9.99.99', '3.99.0', '3.11.99', '3.12.' + '9' * 5000, '4.0.0', '3.16.0', '0.0.0']:
            with self.subTest(value=value[:20]), self.assertRaises(ValidationError) as caught:
                validate_python_version(value)
            self.assertEqual(caught.exception.code, 'unknown_python_version')


class EnvironmentAPITest(ProjectAPITestCase):
    def setUp(self):
        super().setUp()
        self.login(self.owner)

    def patch(self, **body):
        return self.client.patch(self.detail, body, format='json')

    def state(self):
        return self.client.get(self.detail).data['analysis_state']

    def test_rejects_missing_python_version_when_saving(self):
        for response in [self.client.post(LIST, {**VALID, 'python_version': '9.99.99'}, format='json'),
                         self.patch(python_version='9.99.99')]:
            self.assert_error(response, 400, 'VALIDATION_ERROR', 'python_version')
        self.project.refresh_from_db()
        self.assertEqual(self.project.python_version, '3.11.9')

    def test_tells_when_the_environment_changed_after_the_analysis(self):
        self.assertEqual(self.state()['status'], 'no_file')
        file = DependencyFile.objects.create(project=self.project, raw_content='# x\n')
        self.assertEqual(self.state()['status'], 'not_analysed')
        before = {'python_version': '3.11.9', 'platforms': ['macos', 'windows']}
        run = AnalysisRun.objects.create(
            project=self.project, dependency_file=file, status='completed', environment=before,
            completed_at=timezone.now())
        analysed = {'run_id': run.pk, 'analysed_environment': before, 'analysed_at': run.completed_at}
        self.assertEqual(self.state(), {'status': 'up_to_date', **analysed})

        changed = self.patch(python_version='3.12.9')
        self.assertEqual(changed.data['analysis_state'], {'status': 'environment_changed', **analysed})
        self.assertTrue(self.client.get(f'{self.detail}analyses/').data[0]['is_environment_changed'])
        self.assertTrue(self.client.get(f'/api/analyses/{run.pk}/').data['is_environment_changed'])
        warnings = self.client.get(f'{self.detail}baseline/', {'type': 'agents'}).data['warnings']
        self.assertEqual([row['code'] for row in warnings], ['ENVIRONMENT_CHANGED'])

        self.patch(python_version='3.11.9')
        self.assertEqual(self.state()['status'], 'up_to_date')
        self.patch(platforms=['linux'])
        self.assertEqual(self.state()['status'], 'environment_changed')
        AnalysisRun.objects.create(
            project=self.project, dependency_file=file, status='completed',
            environment={'python_version': '3.11.9', 'platforms': ['linux']})
        self.assertEqual(self.state()['status'], 'up_to_date')
