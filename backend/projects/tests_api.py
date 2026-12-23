import hashlib

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from projects.models import DependencyFile, Project, ProjectMember
from projects.services import mask_url_credentials
from projects.tests import make_project, make_user

LIST = '/api/projects/'
VALID = {'name': 'demo', 'python_version': '3.11.9', 'platforms': ['windows', 'macos']}


class ProjectAPITestCase(APITestCase):
    def setUp(self):
        self.owner = make_user('owner')
        self.member = make_user('member')
        self.outsider = make_user('outsider')
        self.project = make_project(self.owner)
        ProjectMember.objects.create(project=self.project, user=self.member)
        self.detail = f'{LIST}{self.project.pk}/'
        self.members = f'{self.detail}members/'
        self.files = f'{self.detail}dependency-files/'

    def login(self, user):
        self.client.force_authenticate(user)

    def assert_error(self, response, status_code, code, field=None):
        self.assertEqual(response.status_code, status_code, response.data)
        self.assertEqual(response.data['error']['code'], code)
        if field:
            self.assertIn(field, response.data['error']['details'])


class ProjectAccessAPITest(ProjectAPITestCase):
    def call_all(self):
        return [
            self.client.get(self.detail),
            self.client.patch(self.detail, {'name': ''}, format='json'),
            self.client.delete(self.detail),
            self.client.get(self.members),
            self.client.post(self.members, {'username': 'nobody'}, format='json'),
            self.client.post(self.files, {}, format='multipart'),
        ]

    def test_anonymous_gets_401(self):
        for response in [self.client.get(LIST), self.client.post(LIST, VALID), *self.call_all()]:
            self.assert_error(response, 401, 'AUTHENTICATION_REQUIRED')

    def test_outsider_gets_404_even_with_invalid_body(self):
        self.login(self.outsider)
        for response in self.call_all():
            self.assert_error(response, 404, 'NOT_FOUND')
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())

    def test_missing_project_gets_404(self):
        self.login(self.owner)
        for project_id in [self.project.pk + 1000, 2 ** 63]:
            with self.subTest(project_id=project_id):
                response = self.client.get(f'{LIST}{project_id}/')
                self.assert_error(response, 404, 'NOT_FOUND')

    def test_description_length_limit(self):
        self.login(self.owner)
        for length, status_code in [(1000, 200), (1001, 400)]:
            with self.subTest(length=length):
                response = self.client.patch(self.detail, {'description': '가' * length}, format='json')
                self.assertEqual(response.status_code, status_code, response.data)

    def test_token_authentication(self):
        token = Token.objects.create(user=self.member)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(self.client.get(self.detail).status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION='Token invalid')
        self.assert_error(self.client.get(self.detail), 401, 'AUTHENTICATION_FAILED')

    def test_member_can_read_but_not_change(self):
        self.login(self.member)
        self.assertEqual(self.client.get(self.detail).data['role'], 'member')
        self.assertEqual(self.client.get(self.members).status_code, 200)
        for response in [
            self.client.patch(self.detail, {'name': 'x'}, format='json'),
            self.client.delete(self.detail),
            self.client.post(self.members, {'username': 'outsider'}, format='json'),
        ]:
            self.assert_error(response, 403, 'PERMISSION_DENIED')
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, 'demo')
        self.assertEqual(self.project.members.count(), 2)


class ProjectCrudAPITest(ProjectAPITestCase):
    def test_list_contains_only_my_projects(self):
        mine = make_project(self.member, name='mine')
        make_project(self.outsider, name='hidden')
        self.login(self.member)
        response = self.client.get(LIST)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [(p['id'], p['role']) for p in response.data],
            [(mine.pk, 'owner'), (self.project.pk, 'member')],
        )

    def test_create_registers_owner(self):
        self.login(self.outsider)
        response = self.client.post(LIST, {**VALID, 'owner': self.owner.pk}, format='json')
        self.assertEqual(response.status_code, 201)
        project = Project.objects.get(pk=response.data['id'])
        self.assertEqual(project.owner, self.outsider)
        self.assertEqual(project.members.get().role, 'owner')
        self.assertEqual(response.data['owner'], {'id': self.outsider.pk, 'username': 'outsider'})
        self.assertIsNone(response.data['latest_dependency_file'])

    def test_create_rejects_invalid_values(self):
        self.login(self.owner)
        for field, value in [('name', ' '), ('python_version', '3.11'), ('platforms', []),
                             ('platforms', ['android']), ('platforms', ['linux', 'linux']),
                             ('platforms', [{}]), ('platforms', None)]:
            with self.subTest(field=field, value=value):
                response = self.client.post(LIST, {**VALID, field: value}, format='json')
                self.assert_error(response, 400, 'VALIDATION_ERROR', field)
        self.assertEqual(Project.objects.count(), 1)

    def test_owner_can_update_and_delete(self):
        self.login(self.owner)
        response = self.client.patch(self.detail, {'python_version': '3.12.1'}, format='json')
        self.assertEqual((response.status_code, response.data['python_version']), (200, '3.12.1'))
        self.assertEqual(response.data['name'], 'demo')
        response = self.client.patch(self.detail, {'python_version': '3.12'}, format='json')
        self.assert_error(response, 400, 'VALIDATION_ERROR', 'python_version')
        self.client.patch(self.detail, {'owner': self.member.pk}, format='json')
        self.project.refresh_from_db()
        self.assertEqual(self.project.owner, self.owner)
        DependencyFile.objects.create(project=self.project, raw_content='Django')
        self.assertEqual(self.client.delete(self.detail).status_code, 204)
        self.assertFalse(Project.objects.exists())


class ProjectMemberAPITest(ProjectAPITestCase):
    def test_owner_adds_member_who_gains_access(self):
        self.login(self.owner)
        response = self.client.post(self.members, {'username': 'outsider'}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {'user': {'id': self.outsider.pk, 'username': 'outsider'}, 'role': 'member'},
        )
        response = self.client.get(self.members)
        self.assertEqual([m['role'] for m in response.data], ['owner', 'member', 'member'])
        self.assertNotIn('@example.com', response.content.decode())
        self.login(self.outsider)
        self.assertEqual(self.client.get(self.detail).status_code, 200)

    def test_rejects_unknown_inactive_and_duplicate_user(self):
        inactive = make_user('inactive')
        inactive.is_active = False
        inactive.save()
        self.login(self.owner)
        for body in [{}, {'username': 'nobody'}, {'username': 'inactive'}, {'username': ['member']},
                     {'username': {'a': 1}}, {'username': 'a\x00b'}, {'username': None}]:
            with self.subTest(body=body):
                response = self.client.post(self.members, body, format='json')
                self.assert_error(response, 400, 'VALIDATION_ERROR', 'username')
        for username in ['member', 'owner']:
            response = self.client.post(self.members, {'username': username}, format='json')
            self.assert_error(response, 409, 'ALREADY_MEMBER')
        self.assertEqual(self.project.members.count(), 2)

    def test_team_is_limited_to_six_including_the_owner(self):
        self.login(self.owner)
        for number in range(4):
            make_user(f'mate{number}')
            response = self.client.post(self.members, {'username': f'mate{number}'}, format='json')
            self.assertEqual(response.status_code, 201)
        self.assert_error(
            self.client.post(self.members, {'username': 'outsider'}, format='json'), 409, 'TEAM_FULL')
        self.assertEqual(self.project.members.count(), 6)


class MemberCandidateAPITest(ProjectAPITestCase):
    def search(self, q):
        return self.client.get(f'{self.detail}member-candidates/', {'q': q})

    def names(self, q):
        response = self.search(q)
        self.assertEqual(response.status_code, 200, response.data)
        return [user['username'] for user in response.data]

    def test_finds_by_part_of_username_with_exact_name_first(self):
        make_user('a-kim')
        make_user('kim')
        self.login(self.owner)
        self.assertEqual(self.names('KIM'), ['kim', 'a-kim'])
        self.assertEqual(self.names('없는사람'), [])
        self.assertEqual(self.names('%%'), [])

    def test_finds_by_whole_email_only_and_never_returns_it(self):
        self.login(self.owner)
        self.assertEqual(self.names('Outsider@Example.com'), ['outsider'])
        for part in ['outsider@example', '@example.com', 'example.com']:
            with self.subTest(part=part):
                self.assertEqual(self.names(part), [])
        self.assertEqual(self.search('outsider').json(), [{'id': self.outsider.pk, 'username': 'outsider'}])

    def test_excludes_members_and_inactive_users_and_limits_results(self):
        self.outsider.is_active = False
        self.outsider.save()
        for index in range(9):
            make_user(f'many{index}')
        self.login(self.owner)
        for name in ['owner', 'member', 'outsider']:
            self.assertEqual(self.names(name), [])
        self.assertEqual(len(self.names('many')), 8)

    def test_rejects_missing_short_or_too_long_query(self):
        self.login(self.owner)
        for q in ['', ' a ', 'a' * 255]:
            with self.subTest(q=q):
                self.assert_error(self.search(q), 400, 'VALIDATION_ERROR', 'q')

    def test_only_owner_can_search(self):
        self.assert_error(self.search('outsider'), 401, 'AUTHENTICATION_REQUIRED')
        self.login(self.member)
        self.assert_error(self.search('outsider'), 403, 'PERMISSION_DENIED')
        self.login(self.outsider)
        self.assert_error(self.search('member'), 404, 'NOT_FOUND')


class DependencyFileAPITest(ProjectAPITestCase):
    def upload(self, content):
        file = SimpleUploadedFile('requirements.txt', content)
        return self.client.post(self.files, {'file': file}, format='multipart')

    def test_member_uploads_and_detail_shows_latest(self):
        self.login(self.member)
        self.assertEqual(self.upload(b'Django==5.2\n').status_code, 201)
        content = '# 한글\r\nrequests\r\n'
        response = self.upload(b'\xef\xbb\xbf' + content.encode())
        self.assertEqual(response.status_code, 201)
        self.assertEqual(set(response.data), {
            'id', 'source', 'content_sha256', 'created_at', 'format', 'python_version', 'unread', 'requirements_txt',
            'unread_lines', 'name'})
        self.assertEqual(response.data['source'], 'upload')
        self.assertEqual(response.data['content_sha256'], hashlib.sha256(content.encode()).hexdigest())
        self.assertEqual(DependencyFile.objects.get(pk=response.data['id']).raw_content, content)
        latest = self.client.get(self.detail).data['latest_dependency_file']
        self.assertEqual(latest, response.data)

    def test_accepts_limits_and_rejects_beyond(self):
        self.login(self.owner)
        self.assertEqual(self.upload(b'a\n' * 100).status_code, 201)
        self.assertEqual(self.upload(b'a\n' + b'#' * (100 * 1024 - 2)).status_code, 201)
        for content in [b'', b' \n', b'\xef\xbb\xbf', b'\xff\xfea\x00', 'a==1 # 한글'.encode('cp949'),
                        b'a\x00b', b'a\n' * 101, b'#' * (100 * 1024 + 1)]:
            with self.subTest(content=content[:12], size=len(content)):
                self.assert_error(self.upload(content), 400, 'VALIDATION_ERROR', 'file')
        self.assertEqual(self.project.dependency_files.count(), 2)

    def test_rejects_file_without_any_readable_package(self):
        self.login(self.owner)
        for content, reason in [
            ('이 파일은 설명서입니다.\n버전 = 없음\n', '1번째 줄: 패키지 이름이나 버전 조건을 읽을 수 없습니다.'),
            ('# 주석만\n', '저장하지 않았습니다.'),
            ('\n-r base.txt\nhttps://example.com/a.whl\n', '2번째 줄: 설치 옵션'),
        ]:
            with self.subTest(content=content):
                response = self.upload(content.encode())
                self.assert_error(response, 400, 'VALIDATION_ERROR', 'file')
                self.assertIn(reason, response.json()['error']['details']['file'][0])
        self.assertFalse(self.project.dependency_files.exists())

    def test_saves_partly_readable_file_with_line_numbers_and_reasons(self):
        self.login(self.owner)
        response = self.upload(
            b'# c\nweb==1.0\nweb = = 2\n--index-url https://u:p@host/simple\n-r base.txt\n./local\n')
        self.assertEqual(response.status_code, 201)
        rows = response.data['unread_lines']
        self.assertEqual([(row['line_number'], row['is_package']) for row in rows], [(3, True), (4, False), (5, True), (6, True)])
        self.assertEqual(rows[0], {
            'line_number': 3, 'text': 'web = = 2', 'reason': '패키지 이름이나 버전 조건을 읽을 수 없습니다.', 'is_package': True})
        self.assertIn('설치 옵션', rows[1]['reason'])
        self.assertNotIn('u:p', rows[1]['text'])
        self.assertIn('내 컴퓨터의 폴더', rows[3]['reason'])
        self.assertEqual(response.data['unread'], [])
        self.assertEqual(self.client.get(self.detail).data['latest_dependency_file']['unread_lines'], rows)
        self.assertEqual(self.upload(b'web==1.0\n').data['unread_lines'], [])

    def test_version_change_is_recorded_separately_from_upload(self):
        self.login(self.member)

        def upload(**data):
            file = SimpleUploadedFile('requirements.txt', b'web==2\n')
            return self.client.post(self.files, {'file': file, **data}, format='multipart')
        self.assertEqual(upload().data['source'], 'upload')
        self.assertEqual(upload(source='version').data['source'], 'version')
        self.assertEqual(self.client.get(self.files).data[0]['source'], 'version')
        for source in ['request', 'restore', 'x']:
            with self.subTest(source=source):
                self.assert_error(upload(source=source), 400, 'VALIDATION_ERROR', 'source')
        self.assertEqual(self.project.dependency_files.count(), 2)

    def test_rejects_missing_file_and_json_body(self):
        self.login(self.owner)
        response = self.client.post(self.files, {'file': 'text'}, format='multipart')
        self.assert_error(response, 400, 'VALIDATION_ERROR', 'file')
        response = self.client.post(self.files, {'file': 'text'}, format='json')
        self.assert_error(response, 415, 'UNSUPPORTED_MEDIA_TYPE')

    def test_url_credentials_are_masked_before_hashing(self):
        self.login(self.owner)
        response = self.upload(b'--index-url https://user:s3cret@pypi.example.com/simple\nweb==1\n')
        saved = DependencyFile.objects.get(pk=response.data['id'])
        self.assertEqual(saved.raw_content, '--index-url https://***@pypi.example.com/simple\nweb==1\n')
        self.assertEqual(saved.content_sha256, hashlib.sha256(saved.raw_content.encode()).hexdigest())

    def test_mask_url_credentials(self):
        for raw, expected in [
            ('a @ git+https://token@github.com/o/r@v1', 'a @ git+https://***@github.com/o/r@v1'),
            ('HTTPS://u:p@ss@host/x', 'HTTPS://***@host/x'),
            ('https://u:se\\\ncret@host/x', 'https://***@host/x'),
            ('https://\\\r\nu:p@host/x', 'https://***@host/x'),
            ('-i "https://u:my pass@host/x"', '-i "https://***@host/x"'),
            ('-i https://u:my\\ pass@host/x', '-i https://***@host/x'),
            ('"https://host" "me@example.com"', '"https://host" "me@example.com"'),
            ('https://host\nme@example.com', 'https://host\nme@example.com'),
            ('git+https://github.com/o/r@v1.0', 'git+https://github.com/o/r@v1.0'),
            ('https://host:8080/a@b', 'https://host:8080/a@b'),
            ('# me@example.com', '# me@example.com'),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(mask_url_credentials(raw), expected)
