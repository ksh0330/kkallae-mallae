import gzip
from itertools import groupby
from pathlib import Path

from django.core import serializers
from django.core.management.base import BaseCommand
from django.core.management.color import no_style
from django.db import connection, transaction

from packages.models import Package

FIXTURE = Path(__file__).resolve().parents[2] / 'fixtures' / 'catalog.json.gz'
BATCH = 1000


class Command(BaseCommand):
    help = (
        '비어 있는 DB에 저장소의 카탈로그(catalog.json.gz)를 넣는다. 결과는 loaddata catalog와 같지만 여러 행을 '
        '한 번에 보내므로 원격 DB에도 쓸 수 있다. 이미 패키지가 있으면 아무것도 바꾸지 않는다.'
    )

    def handle(self, *args, **options):
        if Package.objects.exists():
            self.stdout.write('이미 카탈로그가 있어 건너뜁니다.')
            return
        loaded = []
        # 중간에 끊기면 모두 되돌려, 다음 실행이 일부만 있는 DB를 건너뛰지 않게 한다.
        with transaction.atomic(), gzip.open(FIXTURE, 'rt', encoding='utf-8') as file:
            rows = (item.object for item in serializers.deserialize('json', file))
            for model, objects in groupby(rows, key=type):
                created = model.objects.bulk_create(objects, batch_size=BATCH)
                loaded.append(model)
                self.stdout.write(f'{model.__name__}: {len(created):,}')
            # 번호(pk)를 직접 넣었으므로 PostgreSQL의 다음 번호를 그 뒤로 옮긴다.
            with connection.cursor() as cursor:
                for sql in connection.ops.sequence_reset_sql(no_style(), loaded):
                    cursor.execute(sql)
        self.stdout.write(self.style.SUCCESS('적재 완료'))
