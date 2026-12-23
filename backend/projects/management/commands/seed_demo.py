import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from analysis.models import AnalysisRun
from analysis.services import run_analysis
from projects.files import DEFAULT_NAME, current_file_set
from projects.models import Project
from projects.package_requests import create_request
from projects.services import add_dependency_file, add_member, create_project

PASSWORD_ENV = 'SEED_DEMO_PASSWORD'
LEADER = ('김승현', 'demo-leader@example.com')
MATE = ('하연주', 'demo-mate@example.com')
TEAM = (
    LEADER, MATE,
    ('박지훈', 'demo-jihoon@example.com'), ('이서윤', 'demo-seoyun@example.com'),
    ('최민재', 'demo-minjae@example.com'), ('정하은', 'demo-haeun@example.com'),
)
# 팀이 2명이던 때의 사용자명. 그때 만든 계정이면 지금 이름으로 바꾼다.
OLD_USERNAMES = {LEADER[1]: '시연팀장', MATE[1]: '시연팀원'}
PROJECT = {
    'name': '[시연] 여행 일정 공유', 'description': '시연용 프로젝트입니다. 팀원과 여행 일정을 함께 짜는 서비스입니다.',
    'python_version': '3.12.9', 'platforms': ['windows', 'macos'],
}
# 알려진 취약점이 있고 두 가지 안의 결과가 서로 다른 버전이다(docs/presentation-evidence.md 3절).
REQUIREMENTS = 'djangorestframework==3.16.1\nrequests==2.32.3\nurllib3==1.26.5\n'
REQUEST = {
    'raw_text': 'pip install python-jose', 'requirement': 'python-jose', 'purpose': '로그인 토큰(JWT)을 만들고 확인하려고 합니다.',
}


class Command(BaseCommand):
    help = (
        '시연용 계정 6개, 팀 프로젝트, 의존성 파일과 분석 결과, 패키지 추가 요청 1건을 만든다. '
        '이미 있는 것은 건너뛴다. 분석과 판정은 PyPI와 OSV를 실제로 조회하므로 인터넷이 필요하다.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--password', help=f'시연 계정의 비밀번호. 없으면 환경변수 {PASSWORD_ENV}를 쓴다. '
            '계정이 이미 있으면 생략할 수 있고, 적으면 그 비밀번호로 바꾼다.')

    def handle(self, *args, **options):
        leader, *mates = self._accounts(options['password'] or os.getenv(PASSWORD_ENV, ''))
        project = self._project(leader, mates)
        # 외부 조회에 실패하면 여기서 멈춘다. 다시 실행하면 남은 단계부터 이어서 한다.
        run = self._analysis(project)
        request = self._request(project, mates[0])
        self.stdout.write(self.style.SUCCESS(
            f'시연 준비 완료: 프로젝트 {project.pk}, 분석 {run.pk}, 추가 요청 {request.pk}'))
        self.stdout.write('로그인: ' + ', '.join(
            f'{user.email} ({user.username}, {"팀장" if user == leader else "팀원"})' for user in (leader, *mates)))

    @transaction.atomic
    def _accounts(self, password):
        users = []
        for username, email in TEAM:
            user = get_user_model().objects.filter(email=email).first()
            if user is not None and user.username not in (username, OLD_USERNAMES.get(email)):
                raise CommandError(f'{email}은 시연용으로 만든 계정이 아니어서 바꾸지 않습니다.')
            if get_user_model().objects.filter(username=username).exclude(email=email).exists():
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
    def _project(self, leader, mates):
        project = Project.objects.filter(owner=leader, name=PROJECT['name']).first()
        self._report('프로젝트', PROJECT['name'], project is None)
        project = project or create_project(leader, **PROJECT)
        for mate in mates:
            if not project.members.filter(user=mate).exists():
                add_member(project, mate)
        if not project.dependency_files.exists():
            add_dependency_file(project, REQUIREMENTS, name=DEFAULT_NAME)
        return project

    def _analysis(self, project):
        run = project.analysis_runs.filter(status=AnalysisRun.Status.COMPLETED).first()
        self._report('분석', '의존성 파일', run is None)
        if run is not None:
            return run
        run = run_analysis(project, current_file_set(project))
        if run.status != AnalysisRun.Status.COMPLETED or any(plan['status'] == 'unknown' for plan in run.plans):
            run.delete()
            raise CommandError('PyPI나 OSV에서 확인하지 못한 것이 있어 분석을 저장하지 않았습니다. 잠시 뒤 다시 실행해 주세요.')
        return run

    def _request(self, project, mate):
        request = project.package_requests.filter(requirement=REQUEST['requirement']).first()
        self._report('추가 요청', REQUEST['requirement'], request is None)
        if request is not None:
            return request
        request = create_request(project, mate, **REQUEST)
        if any(reason['code'] == 'LOOKUP_FAILED' for reason in request.verdict_detail['reasons']):
            request.delete()
            raise CommandError('PyPI나 OSV 조회에 실패해 추가 요청을 저장하지 않았습니다. 잠시 뒤 다시 실행해 주세요.')
        return request

    def _report(self, kind, name, created):
        self.stdout.write(f'{kind} {name}: {"만드는 중" if created else "이미 있어 건너뜀"}')
