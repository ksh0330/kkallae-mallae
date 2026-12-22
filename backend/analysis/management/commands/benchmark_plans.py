import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from itertools import islice
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from analysis.benchmark import METHODS, measure, sample_files, summarize
from analysis.resolver import uv_path
from vulnerabilities.osv import Source

PYTHON, PLATFORMS = '3.11.9', ('windows', 'macos')
SECONDS_PER_FILE = 120


class Command(BaseCommand):
    help = '과거 버전으로 고정한 파일에서 따로 올리기와 두 가지 안을 비교한다. PyPI와 OSV를 실제로 조회한다.'

    def add_arguments(self, parser):
        parser.add_argument('--files', type=int, default=30)
        parser.add_argument('--size', type=int, default=8, help='파일 하나의 패키지 수')
        parser.add_argument('--before', type=date.fromisoformat, default=date(2024, 12, 22))
        parser.add_argument('--top', type=int, default=400, help='다운로드 순위 범위')
        parser.add_argument('--seed', type=int, default=20261222)
        parser.add_argument('--output', type=Path)

    def handle(self, *args, **options):
        if uv_path() is None:
            raise CommandError('uv가 필요합니다.')
        environments = [(PYTHON, platform) for platform in PLATFORMS]
        files = sample_files(
            options['seed'], options['size'], options['before'], PYTHON, options['top'])

        def run(lines):
            deadline = time.monotonic() + SECONDS_PER_FILE
            try:
                return measure(lines, environments, Source(deadline), deadline), ''
            except Exception as exc:  # 하나가 실패해도 나머지는 재고, 실패한 수를 결과에 남긴다
                return None, f'{type(exc).__name__}: {exc}'
            finally:
                connection.close()

        cases, skipped, errors = [], 0, []
        with ThreadPoolExecutor(max_workers=4) as pool:
            while len(cases) < options['files'] and skipped + len(errors) < options['files'] * 5:
                batch = list(islice(files, options['files'] - len(cases)))
                for lines, (case, error) in zip(batch, pool.map(run, batch)):
                    if case:
                        cases.append(case)
                    elif error:
                        errors.append({'files': lines, 'error': error})
                    else:
                        skipped += 1
        report = {
            'measured_at': timezone.now().isoformat(timespec='seconds'), 'python_version': PYTHON,
            'platforms': PLATFORMS, **{key: options[key] for key in ('files', 'size', 'top', 'seed')},
            'before': options['before'].isoformat(), 'not_installable_from_start': skipped, 'errors': errors,
            'summary': summarize(cases), 'cases': cases,
        }
        if options['output']:
            options['output'].write_text(
                json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        summary = report['summary']
        self.stdout.write(f'측정 {len(cases)}개, 처음부터 설치 불가 {skipped}개, 실패 {len(errors)}개')
        self.stdout.write(f'변경 전: 취약점 {summary["before"]["vulnerabilities"]}개')
        for method in METHODS:
            row = summary[method]
            self.stdout.write(
                f'{method}: 설치 가능 {row["installable"]}개, 취약점 {row["vulnerabilities"]}개, '
                f'주 버전 변경 {row["major"]}개')
        for item in errors:
            self.stdout.write(f'실패: {item["error"]}')
