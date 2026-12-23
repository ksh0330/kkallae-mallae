from django.test import SimpleTestCase

from analysis.models import AnalysisRun
from analysis.services import run_analysis
from analysis.tests.helpers import World, needs_uv
from projects.importers import UnreadableFile, convert
from projects.models import DependencyFile, PackageRequest
from projects.package_requests import _approve
from projects.tests_api import ProjectAPITestCase


def read(name, content):
    """(요구사항 줄, {못 읽은 항목: 이유})"""
    result = convert(name, content)
    return result.lines, {entry['text']: entry['reason'] for entry in result.unread}


class ImporterTestCase(SimpleTestCase):
    def assertUnreadable(self, name, content, code):
        with self.assertRaises(UnreadableFile) as caught:
            convert(name, content)
        self.assertEqual(caught.exception.code, code)


class FormatTests(ImporterTestCase):
    def test_requirements_text_is_not_converted(self):
        for name in ['requirements.txt', 'requirements-dev.txt', 'constraints.in', 'README', '']:
            self.assertIsNone(convert(name, 'django==5.2\n'))

    def test_other_config_files_are_refused(self):
        for name in ['setup.toml', 'yarn.lock', 'package.json']:
            self.assertUnreadable(name, 'a = 1', 'unsupported_format')


class PyprojectTests(ImporterTestCase):
    def test_reads_project_dependencies(self):
        lines, unread = read('pyproject.toml', '''
[project]
name = "demo"
dependencies = [
  "Django>=5.0,<6",
  "uvicorn[standard]==0.30.0",
  "pywin32==306; sys_platform == 'win32'",
  "private @ git+https://github.com/o/private?token=secret",
  "bad name here",
]
[project.optional-dependencies]
test = ["pytest"]
[dependency-groups]
dev = ["ruff"]
''')
        self.assertEqual(lines, [
            'Django<6,>=5.0', 'uvicorn[standard]==0.30.0', 'pywin32==306 ; sys_platform == "win32"'])
        self.assertEqual(list(unread), [
            'private @ git+https://github.com/o/private?***', 'bad name here',
            'project.optional-dependencies: test', 'dependency-groups: dev'])
        self.assertIn('인터넷 주소', unread['private @ git+https://github.com/o/private?***'])

    def test_unread_entries_have_a_line_number_and_whether_they_are_installed(self):
        result = convert('pyproject.toml', '[project]\ndependencies = [\n  "ok==1",\n  "x @ https://h/x.whl",\n]\n'
                                           '[dependency-groups]\ndev = ["ruff"]\n')
        self.assertEqual([(e['line_number'], e['is_package']) for e in result.unread], [(4, True), (None, False)])

    def test_uv_sources_outside_pypi_are_not_looked_up(self):
        lines, unread = read('pyproject.toml', '''
[project]
dependencies = ["requests==2.32.3", "Local_Tool>=1"]
[tool.uv.sources]
local-tool = { path = "../tool" }
''')
        self.assertEqual(lines, ['requests==2.32.3'])
        self.assertIn('PyPI', unread['Local_Tool>=1'])

    def test_reads_poetry_versions(self):
        lines, unread = read('pyproject.toml', '''
[tool.poetry.dependencies]
python = "^3.11"
a = "^1.2.3"
b = "^0.2.3"
c = "^0.0.3"
d = "~1.2"
e = "1.4.0"
f = "*"
g = ">=1.0, <2.0"
h = "1.2.*"
i = { version = "^2", extras = ["x"], markers = "sys_platform == 'win32'" }
j = { version = "1.0", python = ">=3.12" }
k = [{ version = "1.0", python = "<3.12" }, { version = "2.0", python = ">=3.12" }]
l = "^1.0 || ^2.0"
m = { git = "https://github.com/o/m.git" }
n = { version = "1.0", optional = true }
[tool.poetry.group.dev.dependencies]
pytest = "*"
''')
        self.assertEqual(lines, [
            'a<2,>=1.2.3', 'b<0.3,>=0.2.3', 'c<0.0.4,>=0.0.3', 'd<1.3,>=1.2', 'e==1.4.0', 'f', 'g<2.0,>=1.0', 'h==1.2.*',
            'i[x]<3,>=2 ; sys_platform == "win32"', 'j==1.0 ; python_full_version >= "3.12"',
            'k==1.0 ; python_full_version < "3.12"', 'k==2.0 ; python_full_version >= "3.12"'])
        self.assertEqual(list(unread), ['l ^1.0 || ^2.0', 'm', 'n', 'tool.poetry.group: dev'])

    def test_rejects_files_without_readable_packages(self):
        self.assertUnreadable('pyproject.toml', '[project\n', 'invalid_format')
        self.assertUnreadable('pyproject.toml', '[project]\nname = "x"\n', 'no_requirements')
        self.assertUnreadable('pyproject.toml', '[project]\ndynamic = ["dependencies"]\n', 'no_requirements')
        # 값의 종류가 예상과 달라도 서버 오류가 나지 않는다.
        for content in ['project = 1', '[project]\ndependencies = "x"', '[project]\ndependencies = [1]',
                        '[tool]\npoetry = []', '[tool.poetry.dependencies]\na = 1', 'a = ' + '[' * 5000]:
            with self.subTest(content=content[:40]), self.assertRaises(UnreadableFile):
                convert('pyproject.toml', content)

    def test_too_many_packages(self):
        names = ', '.join(f'"p{n}==1"' for n in range(101))
        self.assertUnreadable('pyproject.toml', f'[project]\ndependencies = [{names}]', 'too_many_lines')


class ImportAPITests(ProjectAPITestCase):
    CONTENT = b'[project]\ndependencies = ["web==1.0", "x @ https://u:pw@h/x.whl"]\n'

    def upload(self, content=CONTENT, name='pyproject.toml'):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.login(self.owner)
        return self.client.post(self.files, {'file': SimpleUploadedFile(name, content)}, format='multipart')

    def test_upload_is_stored_as_requirements_text(self):
        response = self.upload()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['format'], 'pyproject.toml')
        self.assertEqual(response.data['requirements_txt'].splitlines()[1:], ['web==1.0'])
        self.assertTrue(response.data['requirements_txt'].startswith('# pyproject.toml'))
        self.assertEqual(response.data['unread'][0]['text'], 'x @ https://***@h/x.whl')
        self.assertEqual(self.client.get(self.detail).data['latest_dependency_file'], response.data)

    def test_requirements_file_is_kept_as_it_is(self):
        response = self.upload(b'# memo\nweb==1.0\n', 'requirements.txt')
        self.assertEqual((response.data['format'], response.data['unread'], response.data['requirements_txt']),
                         ('', [], '# memo\nweb==1.0\n'))

    def test_unreadable_file_is_a_400(self):
        self.assert_error(self.upload(b'[project'), 400, 'VALIDATION_ERROR', 'file')
        self.assert_error(self.upload(b'x', 'yarn.lock'), 400, 'VALIDATION_ERROR', 'file')
        self.assertFalse(DependencyFile.objects.exists())

    @needs_uv
    def test_analysis_shows_unread_entries_and_does_not_claim_to_be_complete(self):
        self.upload()
        with World({'web': {'1.0': []}}).running():
            body = self.client.post(f'{self.detail}analyses/').json()
        self.assertEqual(body['status'], 'partial')
        self.assertEqual([plan['status'] for plan in body['plans']], ['unknown', 'unknown'])
        self.assertEqual(body['source_file']['format'], 'pyproject.toml')
        self.assertEqual([entry['text'] for entry in body['source_file']['unread']], ['x @ https://***@h/x.whl'])

    @needs_uv
    def test_groups_left_out_do_not_make_the_analysis_partial(self):
        self.upload(b'[project]\ndependencies = ["web==1.0"]\n[dependency-groups]\ndev = ["ruff"]\n')
        with World({'web': {'1.0': []}}).running():
            run = run_analysis(self.project, self.project.dependency_files.first())
        self.assertEqual((run.status, run.plans[0]['status']), (AnalysisRun.Status.COMPLETED, 'resolved'))

    def test_unread_entries_survive_an_approved_request(self):
        self.upload()
        request = PackageRequest(project=self.project, requester=self.member, requirement='flask==3.0', verdict='pass')
        latest = self.project.dependency_files.first()
        _approve(request, self.owner, latest, '')
        saved = self.project.dependency_files.first()
        self.assertIn('flask==3.0', saved.raw_content)
        self.assertEqual((saved.format, saved.unread), (latest.format, latest.unread))
