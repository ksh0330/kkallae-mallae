import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from analysis.models import AnalysisRun
from analysis.services import run_analysis
from projects.files import DEFAULT_NAME, current_file_set
from projects.importers import convert
from projects.models import PackageRequest, Project
from projects.package_requests import create_request, decide_request
from projects.services import add_dependency_file, add_member, create_project

PASSWORD_ENV = 'SEED_DEMO_PASSWORD'
LEADER = ('하연주', 'demo-leader@example.com')
MATE = ('김승현', 'demo-mate@example.com')
TEAM = (
    LEADER, MATE,
    ('박지훈', 'demo-jihoon@example.com'), ('이서윤', 'demo-seoyun@example.com'),
    ('최민재', 'demo-minjae@example.com'), ('정하은', 'demo-haeun@example.com'),
)
# 예전에 쓰던 사용자명. 그때 만든 계정이면 지금 이름으로 바꾼다. 팀장과 팀원의 이름은 서로 바뀐 적이 있다.
OLD_USERNAMES = {LEADER[1]: ('시연팀장', '김승현'), MATE[1]: ('시연팀원', '하연주')}
PROJECT = {
    'name': '여행 일정 공유', 'description': '팀원과 여행 일정을 함께 짜는 서비스입니다.',
    'python_version': '3.12.9', 'platforms': ['windows', 'macos'], 'icon': 'plane',
}
# 알려진 취약점이 있고 두 가지 안의 결과가 서로 다른 버전이다(docs/presentation-evidence.md 3절).
REQUIREMENTS = 'djangorestframework==3.16.1\nrequests==2.32.3\nurllib3==1.26.5\n'
REQUEST = {
    'raw_text': 'pip install python-jose', 'requirement': 'python-jose', 'purpose': '로그인 토큰(JWT)을 만들고 확인하려고 합니다.',
}

# 둘러보고 눌러 볼 프로젝트. 파일과 요청만 정해 두고 분석과 판정 결과는 실제 조회로 만든다.
# team이면 시연 계정 6개가 모두 팀원이고, 아니면 팀장 혼자이다.
SAMPLES = (
    {
        'name': '개인 지출 기록', 'icon': 'money', 'description': '혼자 쓰는 지출 기록 도구를 새로 시작합니다.',
        'python_version': '3.12.10', 'kind': 'new', 'team': False,
        'files': {'requirements.txt': 'openpyxl==3.1.5\npython-dotenv==1.2.4\nschedule==1.2.2\n'},
        'requests': (),
    },
    {
        'name': '독서 모임 서비스', 'icon': 'book', 'description': '읽을 책과 모임 일정을 함께 정하는 서비스입니다.',
        'python_version': '3.12.10', 'kind': 'new', 'team': True,
        'files': {'requirements.txt': 'python-dotenv==1.2.4\n'},
        # (요청자 순번, 패키지, 이유, 처리). 순번 0이 팀장이고, 처리가 없으면 승인 대기로 둔다.
        # 여러 팀원이 나눠 승인하고 거절한다. 여기서는 요청한 사람과 다른 사람이 처리한다.
        'requests': (
            (3, 'openpyxl', '모임 기록을 엑셀로 내려받습니다.', (1, 'approved', '')),
            (4, 'qrcode', '모임 초대 QR 코드를 만듭니다.', (0, 'approved', '')),
            (5, 'ecdsa', '서명 기능에 쓰려고 합니다.', (2, 'rejected', '알려진 취약점이 있어 넣지 않습니다.')),
            (1, 'PyJWT', '로그인 토큰(JWT)을 만듭니다.', None),
            (2, 'httpx', '책 정보 API를 부릅니다.', None),
            (4, 'python-jose', '예전에 쓰던 JWT 도구입니다.', None),
        ),
    },
    {
        'name': '영화 추천 서비스', 'icon': 'heart', 'description': '좋아할 만한 영화를 골라 주는 서비스입니다.',
        # 예전 이름과 설명으로 만든 것도 --reset이 지운다.
        'old_samples': {'오래된 Flask 서비스': ('Dockerfile로 배포하는 예전 Flask 서비스입니다.',)},
        'python_version': '3.11.9', 'kind': 'existing', 'team': True,
        'files': {
            'Dockerfile': 'FROM python:3.11-slim\nWORKDIR /app\nCOPY requirements.txt .\n'
                          'RUN pip install --no-cache-dir -r requirements.txt\n'
                          'RUN pip install --no-cache-dir gunicorn==20.1.0\nCOPY . .\nCMD ["gunicorn", "app:app"]\n',
            'requirements.txt': 'flask==2.2.2\njinja2==3.1.2\nrequests==2.28.0\npython-dotenv\ngunicorn>=20\n',
        },
        # 팀장 혼자 처리한 기록
        'requests': (
            (1, 'Markdown', '영화 소개 글을 화면에 보여 줍니다.', (0, 'approved', '')),
            (2, 'PyYAML==5.3', '추천 설정 파일을 읽습니다.', (0, 'rejected', '취약점이 있는 버전은 받지 않습니다.')),
        ),
    },
    {
        'name': '여행 사진 꾸미기', 'icon': 'image', 'description': '여행에서 찍은 사진을 꾸며 주는 서비스입니다.',
        'old_samples': {'이미지 변환 서버': (
            'requirements.txt와 Dockerfile을 함께 분석합니다.',
            'requirements.txt와 Dockerfile에 적힌 버전이 서로 다릅니다.',
        )},
        'python_version': '3.11.9', 'kind': 'existing', 'team': False,
        'files': {
            'requirements.txt': 'flask==3.1.3\ngunicorn==22.0.0\nwerkzeug==3.1.9\n',
            'Dockerfile': 'FROM python:3.11-slim\nWORKDIR /app\nCOPY requirements.txt .\n'
                          'RUN pip install --no-cache-dir -r requirements.txt gunicorn==20.1.0 werkzeug==2.2.2\n'
                          'COPY . .\nCMD ["gunicorn", "app:app"]\n',
        },
        'requests': (),
    },
)


# 이름 앞에 붙이던 말. 그때 만든 프로젝트는 이름을 바꿔 이어 쓴다.
OLD_PREFIX = '[시연] '


class Command(BaseCommand):
    help = (
        '시연용 계정 6개, 프로젝트 5개, 의존성 파일과 분석 결과, 패키지 추가 요청을 만든다. '
        '이미 있는 것은 건너뛴다. 분석과 판정은 PyPI와 OSV를 실제로 조회하므로 인터넷이 필요하다.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--password', help=f'시연 계정의 비밀번호. 없으면 환경변수 {PASSWORD_ENV}를 쓴다. '
            '계정이 이미 있으면 생략할 수 있고, 적으면 그 비밀번호로 바꾼다.')
        parser.add_argument(
            '--reset', action='store_true',
            help=f'둘러보기용 프로젝트 {len(SAMPLES)}개를 지우고 처음 상태로 다시 만든다. 직접 만든 프로젝트는 그대로 둔다.')

    def handle(self, *args, **options):
        leader, *mates = self._accounts(options['password'] or os.getenv(PASSWORD_ENV, ''))
        self._rename(leader)
        if options['reset']:
            self._reset(leader)
        project = self._project(leader, mates)
        # 외부 조회에 실패하면 여기서 멈춘다. 다시 실행하면 남은 단계부터 이어서 한다.
        run = self._analysis(project)
        request = self._request(project, mates[0], REQUEST['requirement'], REQUEST['purpose'])
        for sample in SAMPLES:
            self._sample(leader, mates, sample)
        self.stdout.write(self.style.SUCCESS(
            f'시연 준비 완료: 프로젝트 {project.pk}, 분석 {run.pk}, 추가 요청 {request.pk}'))
        self.stdout.write('로그인: ' + ', '.join(
            f'{user.email} ({user.username}, {"팀장" if user == leader else "팀원"})' for user in (leader, *mates)))

    @transaction.atomic
    def _accounts(self, password):
        users = []
        accounts = get_user_model().objects
        for username, email in TEAM:
            user = accounts.filter(email=email).first()
            if user is not None and user.username not in (username, *OLD_USERNAMES.get(email, ())):
                raise CommandError(f'{email}은 시연용으로 만든 계정이 아니어서 바꾸지 않습니다.')
        # 사용자명은 겹칠 수 없으므로, 두 이름을 맞바꿀 때는 잠시 이메일을 사용자명으로 둔다.
        for username, email in (LEADER, MATE):
            accounts.filter(email=email).exclude(username=username).update(username=email)
        for username, email in TEAM:
            user = accounts.filter(email=email).first()
            if accounts.filter(username=username).exclude(email=email).exists():
                raise CommandError(f'사용자명 {username}을 다른 계정이 쓰고 있어 시연 계정을 만들 수 없습니다.')
            if user is None and not password:
                raise CommandError(f'시연 계정의 비밀번호를 환경변수 {PASSWORD_ENV}나 --password로 정해 주세요.')
            created = user is None
            user = user or get_user_model()(username=username, email=email)
            if password:
                try:
                    validate_password(password, user=user)
                except ValidationError as exc:
                    raise CommandError(' '.join(exc.messages)) from exc
                user.set_password(password)
            if password or user.username != username:
                user.username = username
                user.save()
            self._report('계정', email, created)
            users.append(user)
        return users

    @transaction.atomic
    def _rename(self, leader):
        for name in (PROJECT['name'], *(sample['name'] for sample in SAMPLES)):
            Project.objects.filter(owner=leader, name=OLD_PREFIX + name).update(name=name)
        Project.objects.filter(owner=leader, name=PROJECT['name']).update(description=PROJECT['description'])

    @staticmethod
    def _set_icon(project, icon):
        # 아이콘이 생기기 전에 만든 프로젝트에만 넣는다. 직접 고른 아이콘은 그대로 둔다.
        if project.icon == Project.Icon.FOLDER:
            project.icon = icon
            project.save(update_fields=['icon'])

    @staticmethod
    def _samples_of(leader, sample):
        # 팀장이 직접 만든 같은 이름의 프로젝트와 구분하려고 설명까지 맞춰 본다.
        return Project.objects.filter(owner=leader, name=sample['name'], description=sample['description'])

    @transaction.atomic
    def _reset(self, leader):
        for sample in SAMPLES:
            old = [
                Project.objects.filter(owner=leader, name__in=(name, OLD_PREFIX + name), description__in=descriptions)
                for name, descriptions in sample.get('old_samples', {}).items()
            ]
            for projects in (self._samples_of(leader, sample), *old):
                for project in projects:
                    self.stdout.write(f'프로젝트 {project.name}: 지움')
                    project.delete()

    @transaction.atomic
    def _project(self, leader, mates):
        project = Project.objects.filter(owner=leader, name=PROJECT['name']).first()
        self._report('프로젝트', PROJECT['name'], project is None)
        project = project or create_project(leader, **PROJECT)
        self._set_icon(project, PROJECT['icon'])
        for mate in mates:
            if not project.members.filter(user=mate).exists():
                add_member(project, mate)
        if not project.dependency_files.exists():
            add_dependency_file(project, REQUIREMENTS, name=DEFAULT_NAME)
        return project

    def _sample(self, leader, mates, sample):
        team = (leader, *mates)
        with transaction.atomic():
            project = self._samples_of(leader, sample).first()
            self._report('프로젝트', sample['name'], project is None)
            project = project or create_project(
                leader, name=sample['name'], description=sample['description'],
                python_version=sample['python_version'], platforms=PROJECT['platforms'], kind=sample['kind'],
                icon=sample['icon'])
            self._set_icon(project, sample['icon'])
            for mate in mates if sample['team'] else ():
                if not project.members.filter(user=mate).exists():
                    add_member(project, mate)
            if not project.dependency_files.exists():
                for name, content in sample['files'].items():
                    converted = convert(name, content)
                    extra = {} if converted is None else {
                        'format': converted.label, 'unread': converted.unread,
                        'python_version': converted.python_version}
                    add_dependency_file(
                        project, converted.requirements_txt if converted else content, name=name, **extra)
        # 승인하면 파일이 바뀌므로 요청을 처리한 뒤 분석한다.
        for index, requirement, purpose, decision in sample['requests']:
            request = self._request(project, team[index], requirement, purpose)
            if decision and request.status == PackageRequest.Status.PENDING:
                decider, status, note = decision
                decide_request(request, team[decider], status=status, note=note)
        self._analysis(project)

    def _analysis(self, project):
        # 버전을 정하지 않은 줄이 있으면 '일부 완료'가 되므로 실패만 아니면 있는 것으로 본다.
        run = project.analysis_runs.exclude(status=AnalysisRun.Status.FAILED).first()
        self._report('분석', '의존성 파일', run is None)
        if run is not None:
            return run
        run = run_analysis(project, current_file_set(project))
        if (run.status == AnalysisRun.Status.FAILED or run.items.filter(security_status='unknown').exists()
                or any(plan['status'] == 'unknown' for plan in run.plans)):
            run.delete()
            raise CommandError('PyPI나 OSV에서 확인하지 못한 것이 있어 분석을 저장하지 않았습니다. 잠시 뒤 다시 실행해 주세요.')
        return run

    def _request(self, project, mate, requirement, purpose):
        request = project.package_requests.filter(requirement=requirement).first()
        self._report('추가 요청', requirement, request is None)
        if request is not None:
            return request
        request = create_request(
            project, mate, raw_text=f'pip install {requirement}', requirement=requirement, purpose=purpose)
        if any(reason['code'] == 'LOOKUP_FAILED' for reason in request.verdict_detail['reasons']):
            request.delete()
            raise CommandError('PyPI나 OSV 조회에 실패해 추가 요청을 저장하지 않았습니다. 잠시 뒤 다시 실행해 주세요.')
        return request

    def _report(self, kind, name, created):
        self.stdout.write(f'{kind} {name}: {"만드는 중" if created else "이미 있어 건너뜀"}')
