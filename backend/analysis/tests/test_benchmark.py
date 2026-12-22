from datetime import date, datetime, timezone

from django.test import TestCase

from packages.models import Package, PackageVersion
from vulnerabilities.osv import Source

from ..benchmark import measure, old_version, sample_files, summarize
from .helpers import World, advisory, needs_uv

ENVIRONMENTS = [('3.11.9', 'windows'), ('3.11.9', 'macos')]


def day(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


class SampleTests(TestCase):
    def setUp(self):
        for rank in range(1, 13):
            package = Package.objects.create(
                name=f'p{rank}', normalized_name=f'p{rank}', download_rank=rank, collected_at=day('2026-01-01'),
                source_url='https://example.com')
            for version, released, values in (
                ('1.0', '2023-01-01', {}), ('1.5', '2024-01-01', {}),
                ('1.6', '2024-02-01', {'yanked_status': 'all'}), ('1.7rc1', '2024-03-01', {'is_prerelease': True}),
                ('1.8', '2024-04-01', {'requires_python': '>=3.13'}), ('2.0', '2025-06-01', {}),
            ):
                PackageVersion.objects.create(**{
                    'package': package, 'version': version, 'released_at': day(released), 'yanked_status': 'none',
                    'is_prerelease': False, **values})

    def test_old_version_is_what_could_be_installed_on_that_day(self):
        self.assertEqual(old_version(Package.objects.get(name='p1'), date(2024, 12, 22), '3.11.9'), '1.5')
        self.assertIsNone(old_version(Package.objects.get(name='p1'), date(2022, 1, 1), '3.11.9'))

    def test_samples_are_reproducible(self):
        def take(seed):
            files = sample_files(seed, size=4, before=date(2024, 12, 22), python_version='3.11.9', top=12)
            return [next(files) for _ in range(3)]
        self.assertEqual(take(1), take(1))
        self.assertNotEqual(take(1), take(2))
        self.assertEqual(len(set(take(1)[0])), 4)
        self.assertTrue(all(line.endswith('==1.5') for line in take(1)[0]))


@needs_uv
class MeasureTests(TestCase):
    # web 2.0만 고쳐졌지만 plugin은 web 1.x가 필요하다. 1.1은 취약점이 하나 적다.
    catalog = {
        'web': {'1.0': [], '1.1': [], '2.0': []}, 'plugin': {'1.0': ['web<2']},
    }
    advisories = [
        advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1')),
        advisory('GHSA-2', 'web', ('introduced', '0'), ('fixed', '2.0')),
    ]

    def run_case(self, lines, **changes):
        world = World({**self.catalog, **changes}, self.advisories)
        with world.running():
            return measure(lines, ENVIRONMENTS, Source())

    def test_separate_upgrade_can_break_what_the_plan_keeps_installable(self):
        case = self.run_case(['web==1.0', 'plugin==1.0'])
        self.assertEqual(case['before'], {'installable': True, 'vulnerabilities': 2})
        self.assertEqual(case['separate'], {'installable': False, 'vulnerabilities': None, 'major': None})
        self.assertEqual(case['keep_major'], {'installable': True, 'vulnerabilities': 1, 'major': 0})

    def test_separate_upgrade_works_when_nothing_else_depends_on_it(self):
        case = self.run_case(['web==1.0'])
        self.assertEqual(case['separate'], {'installable': True, 'vulnerabilities': 0, 'major': 1})
        self.assertEqual(case['resolve_all'], {'installable': True, 'vulnerabilities': 0, 'major': 1})

    def test_only_packages_written_in_the_file_count_as_major_changes(self):
        # web 1.1로 올리면 간접 의존성 lib이 2.0으로 바뀐다. 파일에 적은 패키지의 주 버전은 그대로이다.
        case = self.run_case(['web==1.0'], web={'1.0': ['lib<2'], '1.1': ['lib>=2']}, lib={'1.0': [], '2.0': []})
        self.assertEqual(case['keep_major'], {'installable': True, 'vulnerabilities': 1, 'major': 0})

    def test_file_that_was_not_installable_is_skipped(self):
        self.assertIsNone(self.run_case(['web==2.0', 'plugin==1.0']))

    def test_failed_lookup_is_an_error_not_zero_vulnerabilities(self):
        world = World(self.catalog, self.advisories)
        world.osv_down = True
        with world.running(), self.assertRaises(RuntimeError):
            measure(['web==1.0'], ENVIRONMENTS, Source())


class SummaryTests(TestCase):
    def test_change_that_cannot_be_installed_keeps_the_original_vulnerabilities(self):
        failed = {'installable': False, 'vulnerabilities': None, 'major': None}
        good = {'installable': True, 'vulnerabilities': 1, 'major': 2}
        cases = [
            {'before': {'installable': True, 'vulnerabilities': 5}, 'separate': failed, 'keep_major': good,
             'resolve_all': good},
            {'before': {'installable': True, 'vulnerabilities': 3}, 'separate': good, 'keep_major': good,
             'resolve_all': good},
        ]
        result = summarize(cases)
        self.assertEqual(result['before'], {'files': 2, 'vulnerabilities': 8})
        self.assertEqual(result['separate'], {'installable': 1, 'vulnerabilities': 6, 'major': 2})
        self.assertEqual(result['keep_major'], {'installable': 2, 'vulnerabilities': 2, 'major': 4})
