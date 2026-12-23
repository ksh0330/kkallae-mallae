from django.utils import timezone

from analysis.models import AnalysisRun
from projects.services import add_dependency_file, create_project
from projects.tests_api import ProjectAPITestCase


class DependencyFileHistoryTest(ProjectAPITestCase):
    def setUp(self):
        super().setUp()
        self.old = add_dependency_file(
            self.project, 'web==1\n# 메모\n', format='uv.lock', unread=[{'text': 'x', 'is_package': True}], python_version='3.12')
        self.new = add_dependency_file(self.project, 'web==2\nidna==3\n')

    def restore(self, file):
        return self.client.post(f'{self.files}{file.pk}/restore/')

    def test_member_sees_past_files_newest_first(self):
        run = AnalysisRun.objects.create(project=self.project, dependency_file=self.old, status='completed', completed_at=timezone.now())
        self.login(self.member)
        response = self.client.get(self.files)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row['id'] for row in response.data], [self.new.pk, self.old.pk])
        self.assertEqual([row['is_latest'] for row in response.data], [True, False])
        self.assertEqual([row['package_count'] for row in response.data], [2, 1])
        self.assertEqual([row['latest_analysis'] for row in response.data], [
            None, {'id': run.pk, 'status': 'completed', 'completed_at': run.completed_at}])
        self.assertNotIn('requirements_txt', response.data[0])
        detail = self.client.get(f'{self.files}{self.old.pk}/')
        self.assertEqual(detail.data['requirements_txt'], 'web==1\n# 메모\n')

    def test_list_is_empty_without_files(self):
        self.project.dependency_files.all().delete()
        self.login(self.owner)
        self.assertEqual(self.client.get(self.files).data, [])

    def test_restore_adds_a_new_file_and_keeps_history(self):
        self.login(self.member)
        response = self.restore(self.old)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['source'], 'restore')
        self.assertEqual(response.data['requirements_txt'], self.old.raw_content)
        self.assertEqual(
            [response.data[key] for key in ('format', 'unread', 'python_version')],
            ['uv.lock', self.old.unread, '3.12'])
        self.assertEqual(self.project.dependency_files.count(), 3)
        latest = self.client.get(self.detail).data['latest_dependency_file']
        self.assertEqual(latest['id'], response.data['id'])

    def test_refuses_current_content_and_unreadable_file(self):
        self.login(self.owner)
        self.assert_error(self.restore(self.new), 409, 'SAME_AS_LATEST')
        unreadable = add_dependency_file(self.project, '# 메모만\n')
        add_dependency_file(self.project, 'web==3\n')
        self.assert_error(self.restore(unreadable), 409, 'DEPENDENCY_FILE_INVALID')
        self.assertEqual(self.project.dependency_files.count(), 4)

    def test_only_members_and_only_files_of_the_project(self):
        self.assert_error(self.client.get(self.files), 401, 'AUTHENTICATION_REQUIRED')
        self.login(self.outsider)
        for response in [self.client.get(self.files), self.client.get(f'{self.files}{self.old.pk}/'), self.restore(self.old)]:
            self.assert_error(response, 404, 'NOT_FOUND')
        other = create_project(self.owner, name='other', python_version='3.12.9', platforms=['linux'])
        foreign = add_dependency_file(other, 'web==9\n')
        self.login(self.owner)
        self.assert_error(self.restore(foreign), 404, 'NOT_FOUND')
        self.assert_error(self.client.get(f'{self.files}{foreign.pk}/'), 404, 'NOT_FOUND')
