"""여러 의존성 파일을 함께 분석하고, 충돌을 찾고, 수정된 버전을 파일마다 적용하는 흐름."""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from projects.files import current_file_set
from projects.models import ProjectMember

from .helpers import World, advisory, make_project, needs_uv


@needs_uv
class FileSetTests(TestCase):
    def setUp(self):
        self.project = make_project()
        self.client = APIClient()
        self.client.force_authenticate(self.project.owner)
        self.url = f'/api/projects/{self.project.pk}/'
        self.world = World({
            'web': {'1.0': ['core<2'], '1.1': ['core<2'], '2.0': ['core>=2']}, 'core': {'1.0': [], '2.0': []},
            'server': {'1.0': [], '2.0': []}, 'db': {'1.0': []},
        }, [advisory('GHSA-1', 'server', ('introduced', '0'), ('fixed', '2.0'))])

    def upload(self, content, name='requirements.txt', **data):
        response = self.client.post(
            f'{self.url}dependency-files/', {'file': SimpleUploadedFile(name, content.encode()), **data}, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        return response.json()

    def analyse(self, **data):
        with self.world.running():
            response = self.client.post(f'{self.url}analyses/', data, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return response.json()

    def apply(self, run, **data):
        return self.client.post(f'/api/analyses/{run["id"]}/apply/', data, format='json')

    def contents(self):
        return {file.display_name: file.raw_content for file in current_file_set(self.project).files}

    def test_every_file_is_analysed_and_each_line_knows_its_file(self):
        self.upload('server==1.0\n', 'dev.txt')
        self.upload('# 메모\nweb==1.0\n')
        run = self.analyse()
        self.assertEqual(run['status'], 'completed')
        self.assertEqual([file['name'] for file in run['files']], ['requirements.txt', 'dev.txt'])
        self.assertEqual(
            [(item['package_name'], item['source']['name'], item['source']['line_number'], item['security_status'])
             for item in run['items']],
            [('web', 'requirements.txt', 2, 'no_known_vulnerabilities'), ('server', 'dev.txt', 1, 'affected')])
        self.assertEqual(len({item['line_number'] for item in run['items']}), 2)
        self.assertEqual(run['conflicts'], [])
        detail = self.client.get(self.url).json()
        self.assertEqual(detail['analysis_state']['status'], 'up_to_date')
        self.assertEqual([file['name'] for file in detail['dependency_files']], ['requirements.txt', 'dev.txt'])
        self.assertEqual(detail['latest_dependency_file'], detail['dependency_files'][0])

    def test_only_the_newest_file_of_a_name_is_used(self):
        self.upload('server==1.0\n')
        self.upload('db==1.0\n', 'dev.txt')
        self.upload('server==2.0\n', 'Requirements.txt')
        self.assertEqual([item['raw_line'] for item in self.analyse()['items']], ['server==2.0', 'db==1.0'])
        self.assertEqual(
            [row['is_current'] for row in self.client.get(f'{self.url}dependency-files/').json()], [True, True, False])

    def test_different_versions_are_reported_and_fixed_in_every_file(self):
        self.upload('FROM python:3.11\nRUN pip install -r requirements.txt server==1.0\n', 'Dockerfile')
        self.upload('server==2.0  # 화면\n')
        run = self.analyse()
        # 함께 올린 파일을 가리키는 -r은 읽지 못한 항목이 아니다.
        self.assertEqual((run['status'], run['source_file']['unread']), ('completed', []))
        [conflict] = run['conflicts']
        self.assertEqual((conflict['type'], conflict['packages']), ('different_versions', ['server']))
        self.assertEqual(
            [(entry['file'], entry['version']) for entry in conflict['entries']],
            [('requirements.txt', '2.0'), ('Dockerfile', '1.0')])
        self.assertEqual(conflict['fixed_by'], ['resolve_all'])
        self.assertEqual(len(conflict['environments']), 2)
        report = self.client.get(f'/api/analyses/{run["id"]}/report/').content.decode()
        self.assertIn('- 함께 분석한 파일: requirements.txt, Dockerfile', report)
        self.assertIn('## 버전 충돌\n\n- server의 버전이 서로 다릅니다.', report)
        plan = next(plan for plan in run['plan_files'] if plan['strategy'] == 'resolve_all')
        self.assertEqual({file['name'] for file in plan['files']}, {'requirements.txt', 'Dockerfile'})

        self.assertEqual(self.apply(run, strategy='keep_major').status_code, 409)
        response = self.apply(run, strategy='resolve_all')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(self.contents()['requirements.txt'], 'server==2.0  # 화면\n')
        self.assertIn('server==2.0\n', self.contents()['Dockerfile'])
        fixed = self.analyse()
        self.assertEqual((fixed['conflicts'], fixed['status']), ([], 'completed'))
        self.assertEqual([item['osv_ids'] for item in fixed['comparison']['resolved']], [['GHSA-1']])
        self.assertEqual(self.apply(run, strategy='resolve_all').json()['error']['code'], 'FILES_CHANGED')

    def test_included_file_is_not_unread_once_it_is_uploaded(self):
        def unread(file):
            return [entry['text'] for entry in [*file['unread'], *file['unread_lines']]]

        def current():
            detail = self.client.get(self.url).json()
            self.assertEqual(detail['latest_dependency_file'], detail['dependency_files'][0])
            return {file['name']: unread(file) for file in detail['dependency_files']}

        docker = 'FROM python:3.11\nRUN pip install -r requirements.txt server==1.0\n'
        include = 'pip install -r requirements.txt'
        self.assertEqual(unread(self.upload(docker, 'Dockerfile')), [include])
        self.assertEqual(current(), {'Dockerfile': [include]})
        first = self.upload('-r dev.txt\nserver==1.0\n')
        self.assertEqual(unread(first), ['-r dev.txt'])
        self.assertEqual(current(), {'requirements.txt': ['-r dev.txt'], 'Dockerfile': []})
        self.upload('db==1.0\n', 'dev.txt')
        self.assertEqual(set(map(tuple, current().values())), {()})
        # 같은 Dockerfile을 다시 올리거나 버전을 적용해도 응답이 같다.
        self.assertEqual(unread(self.upload(docker, 'Dockerfile')), [])
        response = self.apply(self.analyse(), strategy='resolve_all')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual({tuple(unread(file)) for file in response.json()['files']}, {()})
        # 가리키던 파일을 빼면 다시 읽지 못한 항목이다.
        self.client.delete(f'{self.url}dependency-files/{current_file_set(self.project).files_with("db")[0].pk}/')
        self.assertEqual(current()['requirements.txt'], ['-r dev.txt'])

    def test_versions_that_cannot_be_installed_together_are_reported(self):
        self.upload('core==2.0\n', 'dev.txt')
        self.upload('web==1.0\ndb==1.0\n')
        [conflict] = self.analyse()['conflicts']
        self.assertEqual((conflict['type'], conflict['packages']), ('not_installable', ['core', 'web']))
        self.assertEqual({entry['file'] for entry in conflict['entries']}, {'dev.txt', 'requirements.txt'})
        self.assertEqual(conflict['fixed_by'], ['resolve_all'])

    def test_lines_for_other_environments_do_not_conflict(self):
        self.upload('server==1.0 ; sys_platform == "win32"\n', 'dev.txt')
        self.upload('server==2.0 ; sys_platform == "darwin"\n')
        self.assertEqual(self.analyse()['conflicts'], [])

    def test_chosen_versions_are_applied_and_version_upload_replaces_the_first_file(self):
        self.upload('db\n', 'dev.txt')
        self.upload('server==1.0\n', 'base.txt')
        run = self.analyse()
        for body in ({}, {'versions': {}}, {'versions': {'db': 'x y'}}, {'strategy': 'keep_major', 'versions': {'db': '1.0'}}):
            self.assertEqual(self.apply(run, **body).status_code, 400, body)
        self.assertEqual(self.apply(run, versions={'DB': '1.0'}).status_code, 201)
        self.assertEqual(self.contents(), {'dev.txt': 'db==1.0\n', 'base.txt': 'server==1.0\n'})
        self.upload('db==1.0\nserver==2.0\n', source='version')
        self.assertEqual(self.contents(), {'dev.txt': 'db==1.0\nserver==2.0\n', 'base.txt': 'server==1.0\n'})

    def test_file_can_be_left_out_and_restored(self):
        old = self.upload('db==1.0\n', 'dev.txt')
        new = self.upload('web==1.0\n')
        self.analyse()
        url = f'{self.url}dependency-files/{old["id"]}/'
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.delete(url).json()['error']['code'], 'NOT_CURRENT_FILE')
        detail = self.client.get(self.url).json()
        self.assertEqual([file['id'] for file in detail['dependency_files']], [new['id']])
        self.assertEqual(detail['analysis_state']['status'], 'not_analysed')
        self.assertEqual(self.client.post(f'{url}restore/').status_code, 201)
        self.assertEqual(self.contents(), {'dev.txt': 'db==1.0\n', 'requirements.txt': 'web==1.0\n'})

    def test_request_is_judged_with_every_file_and_approved_into_each_of_them(self):
        self.upload('core==1.0\nserver==1.0\n', 'dev.txt')
        self.upload('server==1.0\n')
        requests = f'{self.url}package-requests/'
        with self.world.running():
            blocked = self.client.post(requests, {'raw_text': 'web==2.0', 'purpose': 'x'}, format='json').json()
            fine = self.client.post(requests, {'raw_text': 'server==2.0', 'purpose': 'x'}, format='json').json()
        self.assertEqual([reason['code'] for reason in blocked['verdict_detail']['reasons']], ['CONFLICT'])
        self.assertEqual(fine['verdict'], 'pass')
        approved = self.client.patch(f'{requests}{fine["id"]}/', {'status': 'approved'}, format='json')
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(self.contents(), {'dev.txt': 'core==1.0\nserver==2.0\n', 'requirements.txt': 'server==2.0\n'})

    def test_exports_and_pins_cover_every_file(self):
        self.upload('db\n', 'dev.txt')
        self.upload('server==2.0\n')
        text = self.client.get(f'{self.url}baseline/', {'type': 'constraints'}).json()
        self.assertIn('server==2.0', text['content'])
        self.assertIn('db', text['content'])
        with self.world.running():
            body = self.client.post(f'{self.url}recommendations/pins/', {'use_ai': False}, format='json').json()
        self.assertEqual(body['recommendations'][0]['source_file']['name'], 'dev.txt')
        self.assertEqual(
            {file['name']: file['requirements_txt'] for file in body['files']},
            {'dev.txt': 'db==1.0\n', 'requirements.txt': 'server==2.0\n'})

    def test_only_members_can_apply_or_leave_out(self):
        file = self.upload('server==1.0\n')
        run = self.analyse()
        stranger = make_project('stranger').owner
        self.client.force_authenticate(stranger)
        url = f'{self.url}dependency-files/{file["id"]}/'
        self.assertEqual(self.apply(run, strategy='resolve_all').status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        ProjectMember.objects.create(project=self.project, user=stranger)
        self.assertEqual(self.apply(run, strategy='resolve_all').status_code, 201)
