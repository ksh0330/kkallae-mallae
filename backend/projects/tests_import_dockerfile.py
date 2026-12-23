from django.core.files.uploadedfile import SimpleUploadedFile

from projects.importers import convert
from projects.tests_api import ProjectAPITestCase
from projects.tests_importers import ImporterTestCase, read


class DockerfileTests(ImporterTestCase):
    def test_reads_python_version_and_pip_install(self):
        content = '''# syntax=docker/dockerfile:1
ARG PYTHON=3.12.4
FROM --platform=linux/amd64 python:${PYTHON}-slim AS base
ENV FLASK_VERSION=3.0.0
RUN apt-get update && apt-get install -y gcc \\
    # 주석
    && pip install --no-cache-dir "flask==$FLASK_VERSION" 'requests[socks]>=2.31' > /dev/null 2>&1
FROM base
RUN --mount=type=cache,target=/root/.cache python -m pip install --upgrade gunicorn==22.0.0; rm -rf /tmp/x
RUN ["pip", "install", "redis==5.0.0"]
RUN uv pip install --system httpx==0.27.0
COPY . /app
CMD ["pip", "install", "never==1"]
'''
        result = convert('Dockerfile', content)
        self.assertEqual(result.python_version, '3.12.4')
        self.assertEqual(result.lines, [
            'flask==3.0.0', 'requests[socks]>=2.31', 'gunicorn==22.0.0', 'redis==5.0.0', 'httpx==0.27.0'])
        self.assertEqual([(e['line_number'], e['text'], e['is_package']) for e in result.unread], [
            (5, 'RUN apt-get update && apt-get install -y gcc', False), (9, 'RUN rm -rf /tmp/x', False)])

    def test_reports_what_it_could_not_read(self):
        lines, unread = read('Dockerfile', '''FROM pytorch/pytorch:2.1
RUN pip install -r requirements.txt -c limits.txt -e . web==1.0 $EXTRA "git+https://github.com/o/r"
RUN pip install --index-url https://download.pytorch.org/whl/cu118 torch==2.1
RUN poetry install --no-root
RUN pip install "broken
RUN conda env create -f environment.yml
''')
        self.assertEqual(lines, ['web==1.0'])
        self.assertEqual(list(unread), [
            'FROM pytorch/pytorch:2.1', 'pip install -r requirements.txt', 'pip install -c limits.txt', 'pip install -e .',
            '$EXTRA', 'git+https://github.com/o/r', 'torch==2.1', 'poetry install --no-root',
            'RUN pip install "broken', 'conda env create -f environment.yml'])
        self.assertIn('그 파일을 올려', unread['pip install -r requirements.txt'])

    def test_reads_multi_line_commands(self):
        lines, unread = read('Dockerfile', '''FROM python:3.12
RUN <<EOF
apt-get update
# pip install no==1
pip install \\
  web==1.0
EOF
RUN python <<EOF
print("pip install no==2")
EOF
RUN pip install last==1.0
''')
        self.assertEqual(lines, ['web==1.0', 'last==1.0'])
        self.assertEqual(list(unread), ['RUN apt-get update', 'RUN python'])

    def test_shell_redirection_is_not_a_version(self):
        # 따옴표가 없으면 셸은 >를 파일 저장으로 읽어 버전 조건 없이 설치한다.
        self.assertEqual(read('Dockerfile', 'FROM python:3.12\nRUN pip install flask>=3.0\n')[0], ['flask'])

    def test_variables_that_keep_growing_are_not_expanded(self):
        content = 'FROM python:3.12\nENV A=xx\n' + 'ENV A=$A$A\n' * 60 + 'RUN pip install web==1.0 $A\n'
        result = convert('Dockerfile', content)
        self.assertEqual(result.lines, ['web==1.0'])
        self.assertLess(max(len(entry['text']) for entry in result.unread), 201)

    def test_names_and_images(self):
        body = 'FROM {}\nRUN pip install web==1.0\n'
        for name in ['Dockerfile', 'dockerfile', 'Dockerfile.dev', 'api.Dockerfile']:
            self.assertEqual(convert(name, body.format('python:3.11')).label, 'Dockerfile')
        for image, version in [
            ('python:3.11-slim', '3.11'), ('docker.io/library/python:3.12.4@sha256:abc', '3.12.4'), ('python', ''),
            ('python:3', ''), ('ubuntu:22.04', ''), ('$BASE', ''), ('localhost:5000/python:3.13', '3.13')]:
            with self.subTest(image=image):
                self.assertEqual(convert('Dockerfile', body.format(image)).python_version, version)

    def test_unreadable(self):
        with self.assertRaisesRegex(ValueError, 'requirements.txt: 패키지 목록이 다른 파일'):
            convert('Dockerfile', 'FROM ubuntu\nRUN apt-get update\nRUN pip install -r requirements.txt\n')
        for content in ['x', 'RUN', 'RUN [', 'RUN [1]', 'FROM', 'ENV', 'ARG', 'RUN pip', 'RUN pip install', 'RUN <<EOF', 'ENV A',
                        'RUN sh -c', '# escape=`\nFROM x `', 'RUN pip install -r', 'RUN ["sh", "-c", "[1]"]']:
            with self.subTest(content=content):
                self.assertUnreadable('Dockerfile', content, 'no_requirements')


class DockerfileUploadTests(ProjectAPITestCase):
    def test_python_version_is_returned_but_the_project_is_not_changed(self):
        self.login(self.owner)
        before = self.project.python_version
        file = SimpleUploadedFile('Dockerfile', b'FROM python:3.9-slim\nRUN pip install web==1.0\n')
        response = self.client.post(self.files, {'file': file}, format='multipart')
        self.assertEqual((response.status_code, response.data['format'], response.data['python_version']), (201, 'Dockerfile', '3.9'))
        detail = self.client.get(self.detail).data
        self.assertEqual((detail['python_version'], detail['latest_dependency_file']), (before, response.data))
