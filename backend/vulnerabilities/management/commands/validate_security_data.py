from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from vulnerabilities.importer import ImportDataError, find_problems


class Command(BaseCommand):
    help = '적재된 카탈로그의 정합성을 검사한다. 위반이 있으면 실패로 끝난다.'

    def add_arguments(self, parser):
        parser.add_argument('--data-dir', type=Path, help='지정하면 이 자료가 모두 적재됐는지도 확인한다')

    def handle(self, *args, **options):
        try:
            problems = find_problems(options['data_dir'])
        except ImportDataError as exc:
            raise CommandError(str(exc)) from exc
        for name, found in problems.items():
            self.stdout.write(f'{"실패" if found else "통과"} {name}: {len(found)}건 {found[:5] or ""}')
        if any(problems.values()):
            raise CommandError('정합성 검사 실패')
        self.stdout.write(self.style.SUCCESS('정합성 검사 통과'))
