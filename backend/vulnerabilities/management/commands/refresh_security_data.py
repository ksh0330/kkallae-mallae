import logging

from django.core.management.base import BaseCommand, CommandError
from packaging.utils import canonicalize_name

from analysis.requirements_parser import RequirementsFileError, parse_requirements
from packages.models import Package
from projects.models import Project
from vulnerabilities.models import PackageVulnerability
from vulnerabilities.osv import Source
from vulnerabilities.store import store_checked

BATCH = 100
SHOWN = 20
logger = logging.getLogger(__name__)


def project_packages():
    """프로젝트마다 가장 최근 의존성 파일에 적힌 패키지."""
    names = set()
    for project in Project.objects.iterator():
        file = project.dependency_files.first()
        try:
            lines = parse_requirements(file.raw_content) if file else []
        except RequirementsFileError:
            continue
        names.update(line.normalized_name for line in lines if line.normalized_name)
    return names


def refresh(names):
    """(저장한 레코드 수, 확인하지 못한 이름). 확인하지 못한 패키지는 이전 자료와 확인 시각을 그대로 둔다."""
    source = Source()
    found = source.advisories(names)
    # OSV는 철회된 레코드를 목록에서 뺀다. 저장된 것이 목록에 없으면 원문을 받아 철회 여부를 반영한다.
    source.load_details(
        osv_id for name, osv_id in PackageVulnerability.objects.filter(
            package__normalized_name__in=[name for name in names if found[name].complete],
            vulnerability__withdrawn_at=None,
        ).values_list('package__normalized_name', 'vulnerability_id') if osv_id not in found[name].records)
    return len(store_checked(source)), [name for name in names if not found[name].complete]


class Command(BaseCommand):
    help = (
        '프로젝트에서 쓰는 패키지와 목록의 패키지를 OSV에서 다시 조회해 취약점 자료와 확인 시각을 갱신한다. '
        '일부가 실패해도 이어서 하고, 실패한 패키지는 이전 자료를 그대로 둔다. 패키지의 최신 버전은 바꾸지 않는다.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--package', action='append', metavar='이름', help='이 패키지만 조회한다. 여러 번 쓸 수 있다.')

    def handle(self, *args, **options):
        if options['package']:
            names = sorted({canonicalize_name(name) for name in options['package']})
        else:
            used = project_packages()
            names = sorted(used) + sorted(
                set(Package.objects.values_list('normalized_name', flat=True)) - used)
        saved, failed = 0, []
        for start in range(0, len(names), BATCH):
            batch = names[start:start + BATCH]
            try:
                count, missing = refresh(batch)
            except Exception:  # 한 묶음의 문제로 나머지를 멈추지 않는다
                logger.exception('취약점 자료 갱신 실패: %s ~ %s', batch[0], batch[-1])
                count, missing = 0, batch
            saved += count
            failed += missing
            self.stdout.write(f'{start + len(batch):,}/{len(names):,}')
        self.stdout.write(
            f'확인한 패키지 {len(names) - len(failed):,}개, 새로 저장한 취약점 기록 {saved:,}개, 실패 {len(failed):,}개')
        if failed:
            rest = f' 외 {len(failed) - SHOWN:,}개' if len(failed) > SHOWN else ''
            self.stdout.write(self.style.WARNING(f'실패: {", ".join(failed[:SHOWN])}{rest}'))
        if names and len(failed) == len(names):
            raise CommandError('모든 패키지를 확인하지 못했습니다. 저장된 자료는 바뀌지 않았습니다.')
