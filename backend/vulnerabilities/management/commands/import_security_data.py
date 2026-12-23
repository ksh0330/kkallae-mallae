from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from vulnerabilities.importer import ImportDataError, import_data


class Command(BaseCommand):
    help = '수집한 PyPI/OSV 자료(data/processed)를 적재한다. 기존 데이터를 지우지 않으며 다시 실행할 수 있다.'

    def add_arguments(self, parser):
        parser.add_argument('--data-dir', type=Path, default=settings.REPO_ROOT / 'data' / 'processed')

    def handle(self, *args, **options):
        try:
            result = import_data(options['data_dir'])
        except ImportDataError as exc:
            raise CommandError(f'적재하지 않았습니다. {exc}') from exc
        for name, count in result.items():
            self.stdout.write(f'{name}: {count:,}')
        self.stdout.write(self.style.SUCCESS('적재 완료'))
