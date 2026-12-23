import shutil
import subprocess
import tempfile
import zipfile
from io import BytesIO
from pathlib import Path
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from projects.models import DependencyFile, ProjectMember
from projects.services import create_project

from . import env_example
from .env_example import build_env_example
from .library import ALIASES, EDITORS, EXTRA, LANGUAGES, MAX_TEMPLATES, NAMES, OS, POPULAR, _without_repeats, build, library, source
from .suggestion import PACKAGES

URL = '/api/gitignore/'


class LibraryTests(SimpleTestCase):
    def test_every_listed_key_exists(self):
        listed = {*OS, *EDITORS, *LANGUAGES, *NAMES, *ALIASES, *POPULAR, *PACKAGES}
        self.assertEqual(listed - set(library()), set())

    def test_extra_items_do_not_hide_collected_ones(self):
        self.assertEqual(len(library()), 240 + len(EXTRA))

    def test_source_and_license_are_recorded(self):
        self.assertEqual(source()['license'], 'CC0-1.0')
        self.assertRegex(source()['commit'], r'^[0-9a-f]{40}$')

    def test_repeated_rules_are_removed_with_their_comment(self):
        seen = {'*.log'}
        self.assertEqual(_without_repeats('# 로그\n*.log\n\n# 캐시\n.cache/\n*.log', seen), '# 캐시\n.cache/')

    def test_venv_folder_is_added_once_before_secrets(self):
        content, _ = build(['python'], 'myenv')
        self.assertIn('### 가상환경 폴더 ###\nmyenv/', content)
        self.assertLess(content.index('myenv/'), content.index('### 비밀 파일 ###'))
        self.assertNotIn('### 가상환경 폴더 ###', build(['python'], '.venv')[0])
        self.assertIn('### 가상환경 폴더 ###\n.venv/\nvenv/\n\n', build(['java'])[0])

    def test_venv_name_must_be_a_single_folder_name(self):
        for name in ('../x', 'a b', '!env', '..'):
            with self.subTest(name=name):
                response = self.client.get(URL, {'templates': 'python', 'venv': name})
                self.assertEqual(response.status_code, 400)

    def test_rule_after_exception_is_kept(self):
        self.assertEqual(_without_repeats('*.log\n!keep.log\n*.log', set()), '*.log\n!keep.log\n*.log')

    def test_base_is_included_once_before_the_item(self):
        content, included = build(['django', 'python'])
        self.assertEqual(included, ['python', 'django'])
        self.assertLess(content.index('### Python ###'), content.index('### Django ###'))

    def test_every_item_ends_with_secret_rules_and_has_no_carriage_return(self):
        for key in library():
            content, _ = build([key])
            self.assertIn('### 비밀 파일 ###', content.split('\n\n')[-2])
            self.assertNotIn('\r', content)


@skipUnless(shutil.which('git'), 'git이 필요합니다.')
class GitBehaviourTests(SimpleTestCase):
    """만든 파일을 실제 git이 어떻게 읽는지 확인한다."""

    def ignored(self, keys, paths):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(['git', 'init', '-q', folder], check=True, capture_output=True)
            (Path(folder) / '.gitignore').write_text(build(keys)[0], encoding='utf-8', newline='\n')
            result = subprocess.run(
                ['git', '-C', folder, '-c', 'core.excludesFile=', 'check-ignore', '--no-index', '--stdin'],
                input='\n'.join(paths).encode(), capture_output=True)
            self.assertIn(result.returncode, (0, 1), result.stderr)
            return set(result.stdout.decode().split())

    def test_secrets_are_ignored_and_example_is_kept_for_every_item(self):
        secrets = {'.env', 'backend/.env', 'frontend/.env.local', 'server.pem', 'id_rsa'}
        for keys in (['windows'], ['node'], ['visualstudio'], [key for key in POPULAR]):
            with self.subTest(keys=keys):
                self.assertEqual(self.ignored(keys, [*secrets, '.env.example', 'backend/.env.example']), secrets)

    def test_example_file_is_never_ignored(self):
        keys = list(library())
        for start in range(0, len(keys), MAX_TEMPLATES):
            chosen = keys[start:start + MAX_TEMPLATES]
            self.assertEqual(self.ignored(chosen, ['.env', '.env.example']), {'.env'})

    def test_django_and_vite_project(self):
        ignored = {
            'backend/venv/a.py', 'backend/db.sqlite3', 'backend/media/a.png', 'backend/app/__pycache__/a.pyc',
            'frontend/node_modules/vue/index.js', 'frontend/dist/index.html', '.DS_Store', 'Thumbs.db', '.vscode/a.json',
        }
        kept = [
            'backend/manage.py', 'backend/requirements.txt', 'backend/app/migrations/0001_initial.py',
            'frontend/package-lock.json', 'frontend/src/lib/api.js', 'frontend/src/main.js', '.vscode/settings.json', 'README.md',
        ]
        keys = ['windows', 'macos', 'visualstudiocode', 'django', 'vite', 'agents']
        self.assertEqual(self.ignored(keys, [*ignored, *kept]), ignored)


class EnvExampleTests(SimpleTestCase):
    def assignments(self, content):
        return [line for line in content.splitlines() if line and not line.startswith('#')]

    def test_every_value_is_empty(self):
        content, names = build_env_example(env_example.TEMPLATES, env_example.PACKAGES)
        self.assertEqual(self.assignments(content), [f'{name}=' for name in names])
        self.assertEqual(len(names), len(set(names)))

    def test_every_group_has_a_source_and_known_key(self):
        for group in [*env_example.TEMPLATES.values(), *env_example.PACKAGES.values(), *env_example.SERVICES.values()]:
            self.assertTrue(group['source'].startswith('https://'))
        self.assertEqual(set(env_example.TEMPLATES) - set(library()), set())

    def test_packages_sharing_a_name_add_it_once(self):
        content, names = build_env_example(['django'], ['openai', 'langchain-openai'])
        self.assertEqual(names, ['SECRET_KEY', 'OPENAI_API_KEY'])
        self.assertEqual(content.count('OPENAI_API_KEY'), 1)

    def test_names_can_be_added_and_removed(self):
        content, names = build_env_example(['django'], ['openai'], ['MY_TOKEN', 'OPENAI_API_KEY'], ['SECRET_KEY'])
        self.assertEqual(names, ['OPENAI_API_KEY', 'MY_TOKEN'])
        self.assertEqual(self.assignments(content), ['OPENAI_API_KEY=', 'MY_TOKEN='])

    def test_without_known_names_only_comments_are_written(self):
        content, names = build_env_example(['java'])
        self.assertEqual((self.assignments(content), names), ([], []))


class GitignoreAPITests(APITestCase):
    def assertInvalid(self, params):
        response = self.client.get(URL, params)
        self.assertEqual((response.status_code, response.json()['error']['code']), (400, 'VALIDATION_ERROR'))
        self.assertIn('templates', response.json()['error']['details'])

    def test_list_is_public_and_has_no_content(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token expired')
        response = self.client.get(f'{URL}templates/')
        self.assertEqual(response.status_code, 200)
        item = next(item for item in response.json()['templates'] if item['key'] == 'vite')
        self.assertEqual(set(item), {'key', 'name', 'category', 'aliases', 'is_popular'})
        self.assertIn('Vue', item['aliases'])

    def test_combines_chosen_items_without_login(self):
        response = self.client.get(URL, {'templates': 'windows, java,windows'})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual((body['filename'], body['templates']), ('.gitignore', ['windows', 'java']))
        self.assertIn('Thumbs.db', body['content'])
        self.assertIn('*.class', body['content'])
        self.assertEqual(body['env_example']['names'], [])

    def test_env_example_uses_items_and_packages(self):
        body = self.client.get(URL, {'templates': 'django', 'packages': 'openai'}).json()
        self.assertEqual(body['env_example']['filename'], '.env.example')
        self.assertEqual(body['env_example']['names'], ['SECRET_KEY', 'OPENAI_API_KEY'])

    def test_download_has_both_files_with_leading_dots(self):
        params = {'templates': 'django', 'packages': 'openai'}
        response = self.client.get(f'{URL}download/', params)
        self.assertEqual((response.status_code, response['Content-Type']), (200, 'application/zip'))
        body = self.client.get(URL, params).json()
        with zipfile.ZipFile(BytesIO(response.content)) as archive:
            files = {name: archive.read(name).decode('utf-8') for name in archive.namelist()}
        self.assertEqual(files, {'.gitignore': body['content'], '.env.example': body['env_example']['content']})
        self.assertEqual(self.client.get(f'{URL}download/').status_code, 400)

    def test_chosen_services_add_empty_names(self):
        body = self.client.get(URL, {'packages': 'service:kakao,service:gms'}).json()['env_example']
        self.assertEqual(body['names'], [
            'KAKAO_REST_API_KEY', 'KAKAO_CLIENT_SECRET', 'KAKAO_JAVASCRIPT_KEY',
            'GMS_API_KEY', 'GMS_API_BASE_URL', 'GMS_MODEL'])
        self.assertIn('GMS_API_KEY=\n', body['content'])

    def test_env_names_only_never_values(self):
        body = self.client.get(URL, {'env_add': 'API_KEY'}).json()
        self.assertEqual(body['env_example']['names'], ['API_KEY'])
        response = self.client.get(URL, {'templates': 'python', 'env_add': 'API_KEY=secret'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('env_add', response.json()['error']['details'])

    def test_unknown_package_is_rejected(self):
        response = self.client.get(URL, {'templates': 'python', 'packages': 'unknown'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('packages', response.json()['error']['details'])

    def test_invalid_input(self):
        self.assertInvalid({})
        self.assertInvalid({'templates': ' , '})
        self.assertInvalid({'templates': 'python,없는것'})
        self.assertInvalid({'templates': ','.join(list(library())[:MAX_TEMPLATES + 1])})


class ProjectSuggestionTests(APITestCase):
    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user(username='owner', email='owner@example.com')
        self.member = users.create_user(username='member', email='member@example.com')
        self.other = users.create_user(username='other', email='other@example.com')
        self.project = create_project(
            owner=self.owner, name='팀 프로젝트', python_version='3.11.9', platforms=['windows', 'macos'])
        ProjectMember.objects.create(project=self.project, user=self.member)
        self.url = f'{URL}projects/{self.project.pk}/'

    def reasons(self, user=None):
        self.client.force_authenticate(user or self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        return {item['key']: item['reason'] for item in response.json()['templates']}

    def test_uses_platforms_and_python_without_file(self):
        self.assertEqual(set(self.reasons()), {'windows', 'macos', 'python'})

    def test_uses_packages_in_latest_file(self):
        DependencyFile.objects.create(project=self.project, raw_content='ansible==9.0.0\n')
        DependencyFile.objects.create(project=self.project, raw_content='Django==5.2.1\n# ansible\nrequests\n')
        reasons = self.reasons(self.member)
        self.assertEqual(reasons['django'], '등록한 패키지 Django')
        self.assertNotIn('ansible', reasons)

    def test_returns_packages_with_known_env_names(self):
        DependencyFile.objects.create(project=self.project, raw_content='requests\nOpenAI==2.0.0\nboto3\n')
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(self.url).json()['packages'], ['openai', 'boto3'])

    def test_unreadable_file_still_suggests_basics(self):
        DependencyFile.objects.create(project=self.project, raw_content='a' * 3_000_000)
        self.assertIn('python', self.reasons())

    def test_other_people_cannot_see_the_project(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.get(f'{URL}projects/999999/').status_code, 404)
