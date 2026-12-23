import json
import tempfile
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from packages.models import Package, PackageDependency, PackageVersion
from packages.testing import fake_api, response
from projects.services import create_project

from .grouping import count_vulnerabilities, group_ids
from .judgement import AFFECTED, NOT_AFFECTED, UNKNOWN, fixed_versions, judge
from .models import PackageVulnerability, Vulnerability, VulnerabilityAlias
from .osv import Source, lookup
from .store import store_checked, store_findings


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


class CountVulnerabilitiesTests(SimpleTestCase):
    def test_same_vulnerability_in_two_databases_counts_once(self):
        self.assertEqual(count_vulnerabilities(['GHSA-a', 'PYSEC-1']), 1)
        self.assertEqual(count_vulnerabilities(['GHSA-a', 'GHSA-b', 'PYSEC-1']), 2)
        self.assertEqual(count_vulnerabilities(['GHSA-a', 'GHSA-a']), 1)
        self.assertEqual(count_vulnerabilities([]), 0)

    def test_known_groups_are_used_only_when_they_cover_every_id(self):
        groups = {'GHSA-a': 'g1', 'GHSA-b': 'g1', 'PYSEC-1': 'g2'}
        self.assertEqual(count_vulnerabilities(['GHSA-a', 'GHSA-b'], groups), 1)
        self.assertEqual(count_vulnerabilities(['GHSA-a', 'PYSEC-1'], groups), 2)
        self.assertEqual(count_vulnerabilities(['GHSA-a', 'GHSA-new'], groups), 2)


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


MODIFIED = '2026-09-10T03:50:09.447249Z'


def osv_record(osv_id, *affected, name='demo', **extra):
    return {
        'id': osv_id, 'modified': '2026-09-10T03:50:09.447249599Z', 'summary': 'demo issue',
        'aliases': ['CVE-2026-1'], 'database_specific': {'severity': 'HIGH'},
        'affected': [{'package': {'name': name, 'ecosystem': 'PyPI'}, **item} for item in affected], **extra,
    }


class FakeOsv:
    """실제 OSV처럼 패키지 단위, 버전 지정, 상세 요청에 답한다."""

    def __init__(self, package=(), version=(), records=(), page_size=100):
        self.ids = {False: list(package), True: list(version)}
        self.records = {record['id']: record for record in records}
        self.page_size = page_size
        self.broken = lambda url, query: False

    def __call__(self, method, url, body):
        if method == 'GET':
            osv_id = url.rsplit('/', 1)[1]
            return response(500, {}) if self.broken(url, None) else response(200, self.records[osv_id])
        results = []
        for query in body['queries']:
            if self.broken(url, query):
                return response(500, {})
            start = int(query.get('page_token', 0))
            ids = self.ids['version' in query]
            page = {'vulns': [{'id': i, 'modified': MODIFIED} for i in ids[start:start + self.page_size]]}
            if start + self.page_size < len(ids):
                page['next_page_token'] = str(start + self.page_size)
            results.append(page if page['vulns'] else {})
        return response(200, {'results': results})


OLD = ecosystem(('introduced', '0'), ('fixed', '2.0'))
UNREADABLE = ecosystem(('introduced', '0'), ('fixed', '2.6.0-cu124'))


class OsvLookupTests(TestCase):
    def look(self, api, version='1.0'):
        with fake_api(api) as self.calls:
            return lookup([('demo', version)])[('demo', version)]

    def test_affected_version(self):
        result = self.look(FakeOsv(['GHSA-1'], ['GHSA-1'], [osv_record('GHSA-1', OLD)]))
        self.assertEqual((result.status, result.error_code), ('success', ''))
        finding, = result.findings
        self.assertEqual((finding.osv_id, finding.judgement, finding.severity), ('GHSA-1', AFFECTED, 'HIGH'))
        self.assertEqual((finding.fixed_versions, finding.aliases), (['2.0'], ['CVE-2026-1']))
        self.assertFalse(finding.api_local_mismatch)

    def test_unaffected_version_has_no_findings(self):
        result = self.look(FakeOsv(['GHSA-1'], [], [osv_record('GHSA-1', OLD)]), version='3.0')
        self.assertEqual((result.status, result.findings), ('success', []))

    def test_undecidable_record_found_only_by_the_package_query_is_unknown(self):
        result = self.look(FakeOsv(['PYSEC-1'], [], [osv_record('PYSEC-1', UNREADABLE)]))
        self.assertEqual([f.judgement for f in result.findings], [UNKNOWN])

    def test_version_query_wins_over_local_judgement_and_mismatch_is_recorded(self):
        result = self.look(FakeOsv(['GHSA-1'], ['GHSA-1'], [osv_record('GHSA-1', OLD)]), version='3.0')
        finding, = result.findings
        self.assertEqual((finding.judgement, finding.api_local_mismatch), (AFFECTED, True))

    def test_local_only_match_is_kept(self):
        finding, = self.look(FakeOsv(['GHSA-1'], [], [osv_record('GHSA-1', OLD)])).findings
        self.assertEqual((finding.judgement, finding.api_local_mismatch), (AFFECTED, True))

    def test_withdrawn_record_is_excluded(self):
        record = osv_record('GHSA-1', OLD, withdrawn='2026-09-10T00:00:00Z')
        self.assertEqual(self.look(FakeOsv(['GHSA-1'], ['GHSA-1'], [record])).findings, [])

    def test_affected_of_other_packages_is_not_used(self):
        record = osv_record('GHSA-1', OLD, name='other')
        record['affected'] += osv_record('x', ecosystem(('introduced', '5')), name='Demo')['affected']
        self.assertEqual(self.look(FakeOsv(['GHSA-1'], [], [record]), version='5.1').findings[0].judgement, AFFECTED)
        self.assertEqual(self.look(FakeOsv(['GHSA-1'], [], [record])).findings, [])

    def test_every_page_is_read(self):
        ids = ['GHSA-1', 'GHSA-2', 'GHSA-3']
        api = FakeOsv(ids, ids, [osv_record(i, OLD) for i in ids], page_size=1)
        self.assertEqual([f.osv_id for f in self.look(api).findings], ids)

    def test_failed_query_is_not_an_empty_result(self):
        api = FakeOsv()
        api.broken = lambda url, query: True
        result = self.look(api)
        self.assertEqual((result.status, result.error_code, result.findings), ('failed', 'osv_failed', []))

    def test_failure_on_a_later_page_keeps_what_was_found(self):
        ids = ['GHSA-1', 'GHSA-2']
        api = FakeOsv(ids, ids, [osv_record(i, OLD) for i in ids], page_size=1)
        api.broken = lambda url, query: bool(query and 'page_token' in query)
        result = self.look(api)
        self.assertEqual((result.status, [f.osv_id for f in result.findings]), ('partial', ['GHSA-1']))

    def test_missing_detail_keeps_the_id(self):
        api = FakeOsv(['GHSA-1', 'MAL-2'], ['MAL-2'], [])
        api.broken = lambda url, query: query is None
        result = self.look(api)
        self.assertEqual((result.status, result.error_code), ('partial', 'osv_failed'))
        self.assertEqual(
            [(f.osv_id, f.judgement, f.unevaluated) for f in result.findings],
            [('GHSA-1', UNKNOWN, ['detail_unavailable']), ('MAL-2', AFFECTED, ['detail_unavailable'])],
        )
        self.assertEqual(result.findings[1].record_type, 'malicious_package')

    def test_unexpected_batch_shape_is_a_failure(self):
        for body in ({}, {'results': []}, {'results': [{'vulns': [{}]}, {}]}):
            with self.subTest(body):
                self.assertEqual(self.look(lambda *_: response(200, body)).status, 'failed')

    def store(self, modified):
        package = Package.objects.create(
            name='demo', normalized_name='demo', source_url='https://pypi.org/', collected_at=timezone.now())
        record = Vulnerability.objects.create(
            osv_id='GHSA-1', alias_group_id='GHSA-1', summary='stored', modified_at=parse_datetime(modified),
            source_url='https://osv.dev/', collected_at=timezone.now())
        PackageVulnerability.objects.create(package=package, vulnerability=record, affected=[OLD])
        VulnerabilityAlias.objects.create(vulnerability=record, alias='CVE-2026-1')

    def test_unchanged_stored_record_is_reused(self):
        self.store(MODIFIED)
        finding, = self.look(FakeOsv(['GHSA-1'], ['GHSA-1'])).findings
        self.assertEqual((finding.summary, finding.aliases, finding.judgement), ('stored', ['CVE-2026-1'], AFFECTED))
        self.assertFalse(any('/vulns/' in url for url in self.calls))

    def test_stored_time_without_fraction_is_the_same_record(self):
        # 수집 데이터는 수정 시각을 초 단위로 저장한다.
        self.store('2026-09-10T03:50:09Z')
        finding, = self.look(FakeOsv(['GHSA-1'], ['GHSA-1'], [osv_record('GHSA-1', OLD)])).findings
        self.assertEqual(finding.summary, 'stored')

    def test_changed_stored_record_is_fetched_again(self):
        self.store('2026-01-01T00:00:00Z')
        finding, = self.look(FakeOsv(['GHSA-1'], ['GHSA-1'], [osv_record('GHSA-1', OLD)])).findings
        self.assertEqual(finding.summary, 'demo issue')

    def test_stored_data_is_used_with_its_time_when_osv_is_down(self):
        self.store(MODIFIED)
        checked = parse_datetime('2026-12-01T00:00:00Z')
        Package.objects.update(osv_status='vulnerabilities_found', osv_checked_at=checked)
        api = FakeOsv()
        api.broken = lambda url, query: True
        result = self.look(api)
        self.assertEqual((result.status, result.error_code, result.stored_checked_at), ('partial', 'osv_failed', checked))
        self.assertEqual([(f.osv_id, f.judgement) for f in result.findings], [('GHSA-1', AFFECTED)])
        # 저장된 자료에서 해당하는 것이 없어도 조회에 성공한 것으로 보지 않는다.
        result = self.look(api, '3.0')
        self.assertEqual((result.status, result.findings, result.stored_checked_at), ('partial', [], checked))
        self.assertIsNone(self.look(FakeOsv()).stored_checked_at)

    def test_nothing_to_look_up(self):
        with fake_api(FakeOsv()) as calls:
            self.assertEqual(lookup([]), {})
        self.assertEqual(calls, [])

    def test_source_judges_other_versions_without_asking_again(self):
        api = FakeOsv(['GHSA-1', 'PYSEC-1'], [], [osv_record('GHSA-1', OLD), osv_record('PYSEC-1', UNREADABLE)])
        with fake_api(api) as calls:
            source = Source()
            advisories = source.advisories(['demo'])['demo']
            count = len(calls)
            source.advisories(['demo'])
            self.assertEqual(len(calls), count)
        self.assertTrue(advisories.complete)
        self.assertEqual(advisories.judge('1.0'), (['GHSA-1'], ['PYSEC-1']))
        self.assertEqual(advisories.judge('3.0'), ([], ['PYSEC-1']))

    def test_source_reports_incomplete_advisories(self):
        api = FakeOsv(['GHSA-1'], [], [])
        api.broken = lambda url, query: query is None
        with fake_api(api):
            advisories = Source().advisories(['demo'])['demo']
        self.assertFalse(advisories.complete)
        self.assertEqual(advisories.judge('1.0'), ([], ['GHSA-1']))
        api.broken = lambda url, query: True
        with fake_api(api):
            self.assertFalse(Source().advisories(['demo'])['demo'].complete)


class StoreFindingsTests(TestCase):
    def setUp(self):
        self.package = Package.objects.create(
            name='demo', normalized_name='demo', source_url='https://pypi.org/', collected_at=timezone.now())

    def save(self, record, name='demo', broken=False):
        api = FakeOsv([record['id']], [record['id']], [record])
        api.broken = lambda url, query: broken and query is None
        with fake_api(api):
            findings = lookup([(name, '1.0')])[(name, '1.0')].findings
        store_findings(findings)
        return Vulnerability.objects.get(pk=record['id'])

    def test_new_record_is_added_to_the_catalog(self):
        record = osv_record('GHSA-1', OLD, details='long', references=[{'type': 'WEB', 'url': 'https://x'}])
        record['database_specific']['cwe_ids'] = ['CWE-1']
        saved = self.save(record)
        self.assertEqual((saved.summary, saved.details, saved.severity), ('demo issue', 'long', 'HIGH'))
        self.assertEqual((saved.cwe_ids, saved.references), (['CWE-1'], record['references']))
        self.assertEqual([a.alias for a in saved.aliases.all()], ['CVE-2026-1'])
        link = saved.package_links.get()
        self.assertEqual((link.package, link.fixed_versions), (self.package, ['2.0']))

    def test_newer_record_replaces_aliases_and_joins_the_same_group(self):
        old = Vulnerability.objects.create(
            osv_id='GHSA-1', alias_group_id='GHSA-1', modified_at=parse_datetime('2020-01-01T00:00:00Z'),
            source_url='https://osv.dev/', collected_at=timezone.now())
        VulnerabilityAlias.objects.create(vulnerability=old, alias='CVE-OLD')
        other = Vulnerability.objects.create(
            osv_id='GHSA-0', alias_group_id='GHSA-0', modified_at=timezone.now(),
            source_url='https://osv.dev/', collected_at=timezone.now())
        VulnerabilityAlias.objects.create(vulnerability=other, alias='CVE-2026-1')
        saved = self.save(osv_record('GHSA-1', OLD))
        self.assertEqual([a.alias for a in saved.aliases.all()], ['CVE-2026-1'])
        self.assertEqual(saved.alias_group_id, 'GHSA-0')

    def test_package_outside_the_catalog_has_no_link(self):
        saved = self.save(osv_record('GHSA-1', OLD, name='other'), name='other')
        self.assertFalse(saved.package_links.exists())

    def test_record_without_details_is_kept_and_does_not_overwrite(self):
        saved = self.save(osv_record('MAL-1', OLD), broken=True)
        self.assertEqual((saved.record_type, saved.summary), ('malicious_package', ''))
        self.save(osv_record('MAL-1', OLD))
        self.assertEqual(self.save(osv_record('MAL-1', OLD), broken=True).summary, 'demo issue')


class StoreCheckedTests(TestCase):
    def setUp(self):
        self.package = Package.objects.create(
            name='demo', normalized_name='demo', source_url='https://pypi.org/', collected_at=timezone.now())

    def run_source(self, api):
        with fake_api(api):
            source = Source()
            source.advisories(['demo', 'outside'])
        store_checked(source)
        self.package.refresh_from_db()

    def test_records_status_and_time_are_updated(self):
        self.run_source(FakeOsv(['GHSA-1'], [], [osv_record('GHSA-1', OLD)]))
        self.assertEqual(self.package.osv_status, 'vulnerabilities_found')
        self.assertIsNotNone(self.package.osv_checked_at)
        self.assertEqual(self.package.vulnerability_links.get().fixed_versions, ['2.0'])
        self.assertEqual(Package.objects.count(), 1)

    def test_failure_keeps_the_previous_status_and_time(self):
        checked = parse_datetime('2026-12-01T00:00:00Z')
        Package.objects.update(osv_status='no_known_vulnerabilities', osv_checked_at=checked)
        api = FakeOsv(['GHSA-1'], [], [])
        for broken in (lambda url, query: True, lambda url, query: query is None):
            api.broken = broken
            self.run_source(api)
            self.assertEqual(
                (self.package.osv_status, self.package.osv_checked_at), ('no_known_vulnerabilities', checked))


class RefreshCommandTests(TestCase):
    def setUp(self):
        for name in ('demo', 'other'):
            Package.objects.create(
                name=name, normalized_name=name, source_url='https://pypi.org/', collected_at=timezone.now())

    def run_command(self, api, *args):
        out = StringIO()
        with fake_api(api):
            call_command('refresh_security_data', *args, stdout=out)
        return out.getvalue()

    def checked(self):
        return set(Package.objects.exclude(osv_checked_at=None).values_list('normalized_name', flat=True))

    def test_project_and_catalog_packages_are_checked(self):
        user = get_user_model().objects.create_user(username='owner', email='owner@example.com')
        project = create_project(user, name='p', python_version='3.11.9', platforms=['windows'])
        project.dependency_files.create(raw_content='outside==1.0\ndemo==1.0\n')
        self.assertIn('확인한 패키지 3개', self.run_command(FakeOsv()))
        self.assertEqual(self.checked(), {'demo', 'other'})
        self.assertEqual(Package.objects.count(), 2)

    def test_one_failure_does_not_stop_the_rest(self):
        api = FakeOsv()
        api.broken = lambda url, query: bool(query and query['package']['name'] == 'demo')
        with patch('vulnerabilities.management.commands.refresh_security_data.BATCH', 1):
            output = self.run_command(api)
        self.assertIn('실패: demo', output)
        self.assertEqual(self.checked(), {'other'})

    def test_unexpected_error_does_not_stop_the_rest(self):
        command = 'vulnerabilities.management.commands.refresh_security_data'
        with (
            patch(f'{command}.BATCH', 1), patch(f'{command}.store_checked', side_effect=[ValueError, set()]),
            self.assertLogs(command, 'ERROR'),
        ):
            self.assertIn('실패 1개', self.run_command(FakeOsv()))

    def test_everything_failing_is_an_error(self):
        api = FakeOsv()
        api.broken = lambda url, query: True
        with self.assertRaises(CommandError):
            self.run_command(api)
        self.assertEqual(self.checked(), set())

    def test_record_withdrawn_later_is_updated(self):
        record = osv_record('GHSA-1', OLD)
        self.run_command(FakeOsv(['GHSA-1'], [], [record]), '--package', 'demo')
        self.assertIsNone(Vulnerability.objects.get().withdrawn_at)
        self.run_command(FakeOsv([], [], [{**record, 'withdrawn': MODIFIED}]), '--package', 'Demo')
        self.assertIsNotNone(Vulnerability.objects.get().withdrawn_at)
        self.assertEqual(Package.objects.get(name='demo').osv_status, 'no_known_vulnerabilities')
