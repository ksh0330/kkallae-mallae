from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from .models import Package, PackageVersion
from .versions import normalize_version, parse_version


class VersionTests(SimpleTestCase):
    def test_equivalent_spellings_share_normalized_value(self):
        self.assertEqual(normalize_version('1.19'), normalize_version('1.19.0'))
        self.assertEqual(normalize_version('1.0-RC1'), normalize_version('1.0rc1'))

    def test_unparseable_version_is_not_guessed(self):
        for raw in ('2.6.0-cu124', '0.1-bulbasaur', '', None):
            self.assertIsNone(parse_version(raw))
            self.assertEqual(normalize_version(raw), '')


class PackageModelTests(TestCase):
    def setUp(self):
        self.package = Package.objects.create(
            name='Demo', normalized_name='demo', source_url='https://pypi.org/project/demo/',
            collected_at=timezone.now(),
        )

    def add(self, version):
        return PackageVersion.objects.create(
            package=self.package, version=version, normalized_version=normalize_version(version),
            yanked_status=PackageVersion.YankedStatus.NONE,
        )

    def test_equivalent_releases_can_coexist_but_same_spelling_cannot(self):
        self.add('1.19')
        self.add('1.19.0')
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.add('1.19')

    def test_defaults_do_not_claim_anything_was_checked(self):
        self.assertEqual(self.package.osv_status, 'not_queried')
        self.assertEqual(self.add('1.0').dependency_status, 'not_collected')
