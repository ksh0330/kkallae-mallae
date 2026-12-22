import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase

from packages.models import Package, PackageDependency, PackageVersion

from .grouping import group_ids
from .judgement import AFFECTED, NOT_AFFECTED, UNKNOWN, fixed_versions, judge
from .models import PackageVulnerability, Vulnerability, VulnerabilityAlias


def ecosystem(*events, versions=()):
    return {
        'versions': list(versions),
        'ranges': [{'type': 'ECOSYSTEM', 'events': [dict([event]) for event in events]}],
    }


GIT = {'type': 'GIT', 'repo': 'https://example.com/r', 'events': [{'introduced': '0'}, {'fixed': 'abc'}]}


class JudgeTests(SimpleTestCase):
    def check(self, affected, expected):
        for version, status in expected.items():
            with self.subTest(version=version):
                self.assertEqual(judge(affected, version).status, status)

    def test_fixed_is_exclusive_and_zero_precedes_everything(self):
        self.check([ecosystem(('introduced', '0'), ('fixed', '2.0'))], {
            '0.dev0': AFFECTED, '1.9': AFFECTED, '2.0rc1': AFFECTED, '2.0': NOT_AFFECTED,
        })

    def test_last_affected_is_inclusive(self):
        self.check([ecosystem(('introduced', '1.0'), ('last_affected', '2.0'))], {
            '0.9': NOT_AFFECTED, '1.0': AFFECTED, '2.0.0': AFFECTED, '2.0.1': NOT_AFFECTED,
        })

    def test_open_ended_range(self):
        self.check([ecosystem(('introduced', '1.0'))], {'0.9': NOT_AFFECTED, '99': AFFECTED})

    def test_limit(self):
        self.check([ecosystem(('introduced', '1.0'), ('limit', '2.0'))], {
            '1.5': AFFECTED, '2.0': NOT_AFFECTED,
        })
        self.check([ecosystem(('introduced', '1.0'), ('limit', '*'))], {'9': AFFECTED})

    def test_unsorted_events(self):
        # PYSEC-2015-23(django)의 실제 이벤트 순서
        self.check([ecosystem(
            ('introduced', '1.7'), ('fixed', '1.7.10'), ('introduced', '1.4'), ('fixed', '1.4.22'),
        )], {
            '1.3': NOT_AFFECTED, '1.4.21': AFFECTED, '1.4.22': NOT_AFFECTED, '1.6': NOT_AFFECTED,
            '1.7.9': AFFECTED, '1.7.10': NOT_AFFECTED,
        })

    def test_versions_and_ranges_are_combined_with_or(self):
        item = ecosystem(('introduced', '3.0'), ('fixed', '3.1'), versions=['1.0'])
        self.check([item], {'1.0.0': AFFECTED, '3.0.5': AFFECTED, '2.0': NOT_AFFECTED})
        self.assertEqual(judge([item], '1.0').matched_by, ['affected[0].versions'])

    def test_every_affected_object_is_evaluated(self):
        items = [ecosystem(('introduced', '1'), ('fixed', '2')), ecosystem(('introduced', '3'), ('fixed', '4'))]
        self.check(items, {'1.5': AFFECTED, '2.5': NOT_AFFECTED, '3.5': AFFECTED})

    def test_unparseable_bound_is_unknown(self):
        # PYSEC-2025-189(torch)의 실제 값
        result = judge([ecosystem(('introduced', '0'), ('last_affected', '2.6.0-cu124'))], '2.5.0')
        self.assertEqual((result.status, result.unevaluated), (UNKNOWN, ['unparseable_version']))

    def test_unparseable_input_matches_only_listed_spelling(self):
        item = ecosystem(('introduced', '0'), ('fixed', '1'), versions=['0.1-bulbasaur'])
        self.check([item], {'0.1-bulbasaur': AFFECTED, '0.1-other': UNKNOWN})

    def test_range_without_introduced_is_unknown(self):
        self.check([ecosystem(('fixed', '2.0'))], {'1.0': UNKNOWN, '3.0': UNKNOWN})

    def test_unsupported_or_missing_evidence_is_unknown(self):
        semver = {'ranges': [{'type': 'SEMVER', 'events': [{'introduced': '0'}, {'fixed': '1.0.0'}]}]}
        for affected in ([semver], [{'ranges': [GIT]}], [{}], []):
            with self.subTest(affected=affected):
                self.assertEqual(judge(affected, '2.0').status, UNKNOWN)

    def test_git_range_is_ignored_when_other_evidence_exists(self):
        item = ecosystem(('introduced', '0'), ('fixed', '2.0'))
        item['ranges'].append(GIT)
        self.check([item], {'1.0': AFFECTED, '2.0': NOT_AFFECTED})

    def test_affected_wins_over_unknown(self):
        self.check([{'ranges': [GIT]}, ecosystem(('introduced', '0'), ('fixed', '2.0'))], {
            '1.0': AFFECTED, '2.0': UNKNOWN,
        })

    def test_fixed_versions_use_only_fixed_events(self):
        item = ecosystem(('introduced', '0'), ('fixed', '2.0'), ('introduced', '3'), ('last_affected', '4'))
        item['ranges'].append(GIT)
        self.assertEqual(fixed_versions([item, item]), ['2.0'])


class GroupTests(SimpleTestCase):
    def test_records_are_joined_through_external_alias(self):
        groups = group_ids(['PYSEC-1', 'GHSA-a', 'GHSA-z'], [('PYSEC-1', 'CVE-1'), ('GHSA-a', 'CVE-1')])
        self.assertEqual(groups, {'PYSEC-1': 'GHSA-a', 'GHSA-a': 'GHSA-a', 'GHSA-z': 'GHSA-z'})


class ImportTests(TestCase):
    """importer의 입력 형식(data/processed)만 본뜬 시험용 값이며 실제 취약점 정보가 아니다."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        affected = {
            'package': {'ecosystem': 'PyPI', 'name': 'Demo'},
            **ecosystem(('introduced', '0'), ('fixed', '2.0'), versions=['1.0']),
        }
        other = {'package': {'ecosystem': 'PyPI', 'name': 'other'}, 'versions': ['1']}
        self.data = {
            'packages': [{
                'name': 'Demo', 'normalized_name': 'demo', 'summary': None, 'latest_version': '2.0',
                'latest_released_at': None, 'requires_python': None, 'license_expression': None,
                'license': None, 'license_status': 'unknown', 'license_classifiers': [], 'keywords': None,
                'classifiers': [], 'project_urls': None, 'repository_url': None,
                'source_url': 'https://pypi.org/project/demo/', 'collected_at': '2026-12-21T00:00:00Z',
            }],
            'package_versions': [self.version('1.0', False), self.version('2.0', True)],
            'dependencies': [{
                'package': 'demo', 'version': '2.0', 'requirement': 'six>=1; extra == "x"',
                'dependency_normalized_name': 'six', 'specifier': '>=1', 'marker': 'extra == "x"',
                'is_optional_extra': True,
            }],
            'vulnerabilities': [
                self.vulnerability('GHSA-a', ['CVE-1'], [other, affected]),
                self.vulnerability('PYSEC-1', ['CVE-1'], [affected]),
            ],
            'package_vulnerabilities': [
                {'package': 'demo', 'osv_id': 'GHSA-a', 'affected_indexes': [1]},
                {'package': 'demo', 'osv_id': 'PYSEC-1', 'affected_indexes': [0]},
            ],
            'vulnerability_query_status': [{
                'package': 'demo', 'status': 'vulnerabilities_found', 'collected_at': '2026-12-21T00:00:00Z',
            }],
        }

    @staticmethod
    def version(version, latest):
        return {
            'package': 'demo', 'version': version, 'is_prerelease': False, 'released_at': None,
            'requires_python': None, 'yanked_status': 'none', 'yanked_reasons': [], 'is_latest': latest,
            'requires_dist_status': 'provided' if latest else 'not_collected',
        }

    @staticmethod
    def vulnerability(osv_id, aliases, affected):
        return {
            'osv_id': osv_id, 'record_type': 'vulnerability', 'alias_group_id': 'GHSA-a', 'summary': 'old',
            'details': None, 'severity_label': None, 'severity': [], 'cwe_ids': [], 'references': [],
            'published_at': None, 'modified_at': '2026-12-20T00:00:00Z', 'withdrawn_at': None,
            'source_url': f'https://osv.dev/vulnerability/{osv_id}', 'collected_at': '2026-12-21T00:00:00Z',
            'aliases': aliases, 'affected': affected,
        }

    def run_import(self):
        for stem, rows in self.data.items():
            (self.folder / f'{stem}.json').write_text(json.dumps(rows), encoding='utf-8')
        call_command('import_security_data', data_dir=self.folder, stdout=StringIO())

    def validate(self, **options):
        call_command('validate_security_data', stdout=StringIO(), **options)

    def test_import_is_repeatable_and_keeps_primary_keys(self):
        def snapshot():
            return [
                list(model.objects.order_by('pk').values()) for model in (
                    Package, PackageVersion, PackageDependency, Vulnerability, VulnerabilityAlias,
                    PackageVulnerability,
                )
            ]
        self.run_import()
        first = snapshot()
        self.assertEqual([len(rows) for rows in first], [1, 2, 1, 2, 2, 2])
        self.run_import()
        self.assertEqual(snapshot(), first)
        self.validate(data_dir=self.folder)

    def test_only_this_packages_affected_objects_are_linked(self):
        self.run_import()
        link = PackageVulnerability.objects.get(vulnerability='GHSA-a')
        self.assertEqual([item['package']['name'] for item in link.affected], ['Demo'])
        self.assertEqual(link.fixed_versions, ['2.0'])

    def test_older_vulnerability_record_is_ignored(self):
        self.run_import()
        self.data['vulnerabilities'][0].update(modified_at='2026-01-01T00:00:00Z', summary='older', aliases=[])
        self.run_import()
        record = Vulnerability.objects.get(pk='GHSA-a')
        self.assertEqual((record.summary, record.aliases.count()), ('old', 1))

    def test_older_package_data_is_ignored(self):
        self.run_import()
        self.data['packages'][0].update(collected_at='2026-01-01T00:00:00Z', summary='older')
        self.data['package_versions'].pop()
        self.run_import()
        self.assertEqual(Package.objects.get().summary, '')
        self.assertEqual(PackageDependency.objects.count(), 1)

    def test_newer_record_updates_aliases_and_regroups(self):
        self.run_import()
        self.data['vulnerabilities'][0].update(
            modified_at='2026-12-22T00:00:00Z', withdrawn_at='2026-12-22T00:00:00Z', aliases=[])
        self.run_import()
        self.assertIsNotNone(Vulnerability.objects.get(pk='GHSA-a').withdrawn_at)
        self.assertEqual(Vulnerability.objects.get(pk='PYSEC-1').alias_group_id, 'PYSEC-1')
        self.validate()

    def test_link_removed_only_when_full_record_drops_the_package(self):
        self.run_import()
        self.data['package_vulnerabilities'].pop()
        record = self.data['vulnerabilities'].pop()
        self.run_import()
        self.assertEqual(PackageVulnerability.objects.count(), 2)
        self.data['vulnerabilities'].append(record)
        self.run_import()
        self.assertEqual(PackageVulnerability.objects.count(), 1)

    def test_new_latest_version_keeps_previous_dependencies(self):
        self.run_import()
        self.data['packages'][0]['latest_version'] = '3.0'
        self.data['package_versions'][1].update(is_latest=False, requires_dist_status='not_collected')
        self.data['package_versions'].append(self.version('3.0', True))
        self.data['dependencies'] = []
        self.run_import()
        self.assertEqual(PackageVersion.objects.get(version='2.0').dependency_status, 'collected')
        self.assertEqual(PackageDependency.objects.count(), 1)

    def test_failed_query_is_not_stored_as_no_vulnerability(self):
        self.data['vulnerability_query_status'][0]['status'] = 'query_failed'
        self.run_import()
        self.assertEqual(Package.objects.get().osv_status, 'query_failed')

    def test_failure_leaves_database_unchanged(self):
        self.run_import()
        self.data['packages'][0]['summary'] = 'changed'
        self.data['vulnerabilities'][1].update(aliases=['C' * 65])
        with self.assertRaisesMessage(CommandError, '길이 초과'):
            self.run_import()
        self.assertEqual(Package.objects.get().summary, '')

    def test_missing_file_and_unknown_package_are_reported(self):
        self.data['package_vulnerabilities'][0]['package'] = 'missing'
        with self.assertRaisesMessage(CommandError, 'missing'):
            self.run_import()
        (self.folder / 'packages.json').unlink()
        with self.assertRaisesMessage(CommandError, '필수 파일'):
            call_command('import_security_data', data_dir=self.folder, stdout=StringIO())

    def test_validation_detects_corruption(self):
        self.run_import()
        PackageVulnerability.objects.filter(vulnerability='GHSA-a').update(fixed_versions=['9'])
        with self.assertRaises(CommandError):
            self.validate()
