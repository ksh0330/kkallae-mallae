"""저장소의 fixture(catalog.json.gz)의 내용 검사. 실제 복원은 약 1분 걸려 여기서는 파일만 확인한다."""

import gzip
import json
from collections import Counter
from pathlib import Path

from django.test import SimpleTestCase

FIXTURE = Path(__file__).parent / 'fixtures' / 'catalog.json.gz'


class CatalogFixtureTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.rows = json.loads(gzip.decompress(FIXTURE.read_bytes()))
        cls.keys = {}
        for row in cls.rows:
            cls.keys.setdefault(row['model'], set()).add(row['pk'])

    def test_only_collected_data_is_included(self):
        # 계정, 프로젝트, 분석 이력 같은 개인 자료가 섞이면 안 된다.
        self.assertEqual(set(self.keys), {
            'packages.package', 'packages.packageversion', 'packages.packagedependency',
            'vulnerabilities.vulnerability', 'vulnerabilities.vulnerabilityalias',
            'vulnerabilities.packagevulnerability',
        })

    def test_at_least_500_real_packages_with_their_source(self):
        packages = [row['fields'] for row in self.rows if row['model'] == 'packages.package']
        self.assertGreaterEqual(len({item['normalized_name'] for item in packages}), 500)
        self.assertTrue(all(item['source_url'].startswith('https://pypi.org/') for item in packages))
        self.assertNotIn('not_queried', Counter(item['osv_status'] for item in packages))

    def test_every_reference_is_inside_the_file(self):
        targets = {'package': 'packages.package', 'package_version': 'packages.packageversion',
                   'vulnerability': 'vulnerabilities.vulnerability'}
        missing = [
            (row['model'], row['pk']) for row in self.rows for field, model in targets.items()
            if field in row['fields'] and row['fields'][field] not in self.keys[model]
        ]
        self.assertEqual(missing, [])
