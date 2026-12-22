import gzip
import json
import tempfile
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone

from packages.models import Package, PackageVersion

TARGET = 'packages.management.commands.load_catalog.FIXTURE'
PACKAGE = {'model': 'packages.package', 'pk': 7, 'fields': {
    'name': 'Demo', 'normalized_name': 'demo', 'source_url': 'https://pypi.org/pypi/demo/json',
    'collected_at': '2026-12-22T00:00:00Z'}}
VERSION = {'model': 'packages.packageversion', 'pk': 9, 'fields': {
    'package': 7, 'version': '1.0', 'yanked_status': 'none'}}


class LoadCatalogTests(TestCase):
    def load(self, rows):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'catalog.json.gz')
            path.write_bytes(gzip.compress(json.dumps(rows).encode()))
            with patch(TARGET, path):
                call_command('load_catalog', stdout=StringIO())

    def test_loads_rows_and_new_rows_get_the_next_number(self):
        self.load([PACKAGE, VERSION])
        self.assertEqual(PackageVersion.objects.get(pk=9).package.normalized_name, 'demo')
        new = Package.objects.create(
            name='new', normalized_name='new', source_url='https://pypi.org', collected_at=timezone.now())
        self.assertGreater(new.pk, 7)

    def test_existing_catalog_is_left_alone(self):
        self.load([PACKAGE])
        self.load([{**PACKAGE, 'fields': {**PACKAGE['fields'], 'name': 'Changed'}}, VERSION])
        self.assertEqual(Package.objects.get().name, 'Demo')
        self.assertFalse(PackageVersion.objects.exists())

    def test_failure_leaves_the_database_empty(self):
        duplicate = {**PACKAGE, 'pk': 8}
        with self.assertRaises(IntegrityError):
            self.load([PACKAGE, duplicate])
        self.assertFalse(Package.objects.exists())
