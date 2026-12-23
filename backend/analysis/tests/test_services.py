from datetime import datetime, timedelta
from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from packages.models import Package
from packages.testing import fake_api, response
from projects.models import DependencyFile
from vulnerabilities.models import Vulnerability

from ..comparison import compare
from ..models import AnalysisItem, AnalysisRun, Finding
from ..services import evaluate_request, run_analysis
from .helpers import World, advisory, make_project, needs_uv

FIXABLE = {
    **advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1')),
    'references': [{'type': 'WEB', 'url': 'https://example.com'}],
}


def add_file(project, content):
    return DependencyFile.objects.create(project=project, raw_content=content)


@needs_uv
class RunAnalysisTests(TestCase):
    def setUp(self):
        self.project = make_project()

    def analyse(self, world, content='web==1.0'):
        self.file = add_file(self.project, content)
        with world.running():
            run = run_analysis(self.project, self.file)
        return AnalysisRun.objects.get(pk=run.pk)

    def test_result_snapshot_and_plans_are_saved(self):
        package = Package.objects.create(
            name='web', normalized_name='web', source_url='https://pypi.org/', collected_at=timezone.now())
        run = self.analyse(World({'web': {'1.0': [], '1.1': []}}, [FIXABLE]))
        self.assertEqual((run.status, run.dependency_file, run.snapshot_content), ('completed', self.file, 'web==1.0'))
        self.assertEqual(run.environment, {'python_version': '3.11.9', 'platforms': ['windows', 'macos']})
        self.assertIsNotNone(run.completed_at)
        item = run.items.get()
        self.assertEqual((item.package, item.query_status, item.security_status), (package, 'success', 'affected'))
        finding = item.findings.get()
        self.assertEqual((finding.vulnerability_id, finding.judgement), ('GHSA-1', 'affected'))
        self.assertEqual(finding.evidence['fixed_versions'], ['1.1'])
        self.assertEqual(finding.evidence['references'], [{'type': 'WEB', 'url': 'https://example.com'}])
        self.assertEqual([plan['strategy'] for plan in run.plans], ['keep_major', 'resolve_all'])
        self.assertEqual(run.plans[0]['changes'], [
            {'package': 'web', 'from': '1.0', 'to': '1.1', 'direct': True, 'major': False}])

    def test_evidence_keeps_only_matched_versions(self):
        record = advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1'))
        record['affected'][0]['versions'] = ['0.9', '1.0']
        self.analyse(World({'web': {'1.0': [], '1.1': []}}, [record]))
        self.assertEqual(Finding.objects.get().evidence['affected'][0]['versions'], ['1.0'])

    def test_failed_save_leaves_nothing_behind(self):
        world = World({'web': {'1.0': [], '1.1': []}}, [FIXABLE])
        with patch('analysis.services.Finding.objects.bulk_create', side_effect=DatabaseError):
            with self.assertRaises(DatabaseError):
                self.analyse(world)
        # 항목이 빠진 분석이 '취약점 없음'처럼 남지 않는다.
        for model in (AnalysisRun, AnalysisItem, Vulnerability):
            self.assertFalse(model.objects.exists(), model.__name__)
        self.assertEqual(self.analyse(world).items.get().findings.count(), 1)

    def test_unconfirmed_lines_make_the_run_partial(self):
        world = World({'web': {'1.0': []}})
        self.assertEqual(self.analyse(world).status, 'completed')
        self.assertEqual(self.analyse(world, 'web>=1.0').status, 'partial')
        world.osv_down = True
        run = self.analyse(world)
        self.assertEqual((run.status, run.items.get().security_status), ('partial', 'unknown'))
        self.assertEqual(run.plans[0]['status'], 'unknown')

    def test_stored_data_and_its_time_are_reported_when_osv_is_down(self):
        Package.objects.create(
            name='web', normalized_name='web', source_url='https://pypi.org/', collected_at=timezone.now())
        world = World({'web': {'1.0': [], '1.1': []}}, [FIXABLE])
        self.assertIsNone(self.analyse(world).items.get().stored_checked_at)
        checked = timezone.now() - timedelta(days=3)
        self.assertIsNotNone(Package.objects.get().osv_checked_at)  # 분석하면 확인 시각도 새로워진다
        Package.objects.update(osv_checked_at=checked)
        world.osv_down = True
        run = self.analyse(world)
        item = run.items.get()
        self.assertEqual((run.status, item.query_status, item.security_status), ('partial', 'partial', 'affected'))
        self.assertEqual((item.stored_checked_at, item.error_code), (checked, 'osv_failed'))
        self.assertEqual(item.findings.get().evidence['queried_at'], checked.isoformat())
        fixed = self.analyse(world, 'web==1.1').items.get()
        self.assertEqual((fixed.security_status, fixed.stored_checked_at), ('unknown', checked))
        with world.running():
            verdict = evaluate_request(self.project, self.file, 'web==1.0')
        self.assertIn('저장된 자료를 대신 썼습니다', verdict['reasons'][-1]['message'])

    def test_previous_run_is_the_last_finished_run_of_the_same_project(self):
        world, other = World({'web': {'1.0': []}}), make_project('other')
        with world.running():
            run_analysis(other, add_file(other, 'web==1.0'))
        first = self.analyse(world)
        self.assertIsNone(first.previous_run)
        self.assertEqual(self.analyse(world, 'a==1\n' * 101).status, 'failed')
        self.assertEqual(self.analyse(world).previous_run, first)

    def test_file_that_cannot_be_analysed_is_recorded_as_failed(self):
        run = self.analyse(World({}), 'a==1\n' * 101)
        self.assertEqual((run.status, run.error_code, run.plans), ('failed', 'too_many_lines', []))
        self.assertFalse(run.items.exists())

    def test_file_without_requirements(self):
        run = self.analyse(World({}), '# 비어 있음\n')
        self.assertEqual((run.status, run.error_code, run.plans), ('failed', 'no_requirements', []))

    def test_file_of_another_project_is_rejected(self):
        other = make_project('other')
        file = add_file(other, 'a==1')
        for call in (lambda: run_analysis(self.project, file), lambda: evaluate_request(self.project, file, 'a')):
            with self.assertRaises(ValueError):
                call()
        self.assertFalse(AnalysisRun.objects.exists())


@needs_uv
class EvaluateRequestTests(TestCase):
    def setUp(self):
        self.project = make_project()

    def judge(self, world, requirement, content='web==1.0'):
        file = add_file(self.project, content) if content else None
        with world.running():
            return evaluate_request(self.project, file, requirement)

    def codes(self, verdict):
        return [reason['code'] for reason in verdict['reasons']]

    def assertVerdict(self, verdict, expected, codes):
        self.assertEqual((verdict['verdict'], self.codes(verdict)), (expected, codes))

    def test_pass_follows_the_contract(self):
        world = World({'web': {'1.0': []}, 'new': {'1.0': ['web']}})
        for content in ('web==1.0', None):
            verdict = self.judge(world, 'new', content)
            self.assertVerdict(verdict, 'pass', [])
            self.assertEqual(set(verdict), {
                'schema_version', 'requirement', 'resolved_version', 'verdict', 'reasons', 'existing_reasons', 'environments',
                'alternatives', 'checked_at'})
            self.assertEqual((verdict['existing_reasons'], verdict['resolved_version']), ([], '1.0'))
            self.assertEqual((verdict['schema_version'], verdict['requirement']), (1, 'new'))
            self.assertEqual(verdict['environments'], [
                {'python_version': '3.11.9', 'platform': 'windows', 'status': 'resolved'},
                {'python_version': '3.11.9', 'platform': 'macos', 'status': 'resolved'},
            ])
            self.assertIsNotNone(datetime.fromisoformat(verdict['checked_at']).tzinfo)

    def test_resolved_version_needs_one_version_in_every_environment(self):
        world = World({'web': {'1.0': []}, 'new': {'1.0': ['web<2'], '2.0': ['web>=2']}})
        self.assertEqual(self.judge(world, 'new')['resolved_version'], '1.0')
        for requirement in ('new==2.0', 'nothing', 'new; sys_platform == "win32"'):
            with self.subTest(requirement):
                self.assertEqual(self.judge(world, requirement)['resolved_version'], '')

    def test_missing_package_or_version(self):
        world = World({'web': {'1.0': []}, 'new': {'1.0': []}})
        for requirement in ('nothing', 'new==9.0', 'new>=5'):
            with self.subTest(requirement):
                self.assertVerdict(self.judge(world, requirement), 'block', ['NOT_FOUND'])

    def test_malicious_package(self):
        records = [advisory('MAL-1', 'new', ('introduced', '0'))]
        self.assertVerdict(
            self.judge(World({'web': {'1.0': []}, 'new': {'1.0': []}}, records), 'new'), 'block', ['MALICIOUS'])
        # PyPI에서 이미 삭제된 악성 패키지
        verdict = self.judge(World({'web': {'1.0': []}}, records), 'new')
        self.assertVerdict(verdict, 'block', ['NOT_FOUND', 'MALICIOUS'])

    def test_conflict(self):
        world = World({'web': {'1.0': []}, 'new': {'1.0': ['web>=2']}})
        verdict = self.judge(world, 'new')
        self.assertVerdict(verdict, 'review', ['CONFLICT'])
        self.assertEqual({e['status'] for e in verdict['environments']}, {'conflict'})
        self.assertNotIn('요청하기 전부터', verdict['reasons'][0]['message'])

    def test_conflict_from_before_the_request_is_not_blamed_on_the_package(self):
        world = World({'web': {'1.0': ['core<2']}, 'core': {'1.0': [], '2.0': []}, 'new': {'1.0': []}})
        verdict = self.judge(world, 'new', 'web==1.0\ncore==2.0')
        self.assertVerdict(verdict, 'review', ['CONFLICT'])
        self.assertIn('요청하기 전부터', verdict['reasons'][0]['message'])
        # 충돌하던 패키지를 맞는 버전으로 바꾸는 요청은 통과한다.
        self.assertVerdict(self.judge(world, 'core==1.0', 'web==1.0\ncore==2.0'), 'pass', [])

    def test_vulnerable_dependency_in_the_new_combination(self):
        world = World(
            {'web': {'1.0': []}, 'new': {'1.0': ['core']}, 'core': {'1.0': []}},
            [advisory('GHSA-1', 'core', ('introduced', '0'))])
        verdict = self.judge(world, 'new')
        self.assertVerdict(verdict, 'review', ['VULNERABLE'])
        reason, = verdict['reasons']
        self.assertEqual((reason['package'], reason['evidence_ids']), ('core', ['GHSA-1']))

    def assertExisting(self, verdict, expected):
        self.assertEqual(
            [(r['code'], r['package'], r['evidence_ids']) for r in verdict['existing_reasons']],
            [('VULNERABLE', package, ids) for package, ids in expected])

    def test_vulnerabilities_from_before_the_request_do_not_change_the_verdict(self):
        world = World(
            {'web': {'1.0': ['core']}, 'core': {'1.0': []}, 'new': {'1.0': ['core']}},
            [advisory('GHSA-1', 'web', ('introduced', '0')), advisory('GHSA-2', 'core', ('introduced', '0'))])
        verdict = self.judge(world, 'new')
        self.assertVerdict(verdict, 'pass', [])
        self.assertExisting(verdict, [('core', ['GHSA-2']), ('web', ['GHSA-1'])])
        # 파일이 없으면 같은 취약점도 이 요청으로 생긴다.
        verdict = self.judge(world, 'new', None)
        self.assertVerdict(verdict, 'review', ['VULNERABLE'])
        self.assertExisting(verdict, [])

    def test_vulnerability_from_a_version_the_request_changed_is_new(self):
        world = World(
            {'web': {'1.0': ['core']}, 'core': {'1.0': [], '2.0': []}, 'new': {'1.0': ['core<2']}},
            [advisory('GHSA-old', 'core', ('introduced', '0')),
             advisory('GHSA-new', 'core', ('introduced', '0'), ('fixed', '2.0'))])
        verdict = self.judge(world, 'new')
        self.assertVerdict(verdict, 'review', ['VULNERABLE'])
        self.assertEqual(verdict['reasons'][0]['evidence_ids'], ['GHSA-new'])
        self.assertExisting(verdict, [('core', ['GHSA-old'])])

    def test_requested_package_is_always_judged(self):
        world = World({'web': {'1.0': [], '1.1': []}}, [advisory('GHSA-1', 'web', ('introduced', '0'))])
        verdict = self.judge(world, 'web==1.1')
        self.assertVerdict(verdict, 'review', ['VULNERABLE'])
        self.assertExisting(verdict, [])

    def test_existing_malicious_package_still_blocks(self):
        world = World({'web': {'1.0': []}, 'new': {'1.0': []}}, [advisory('MAL-1', 'web', ('introduced', '0'))])
        self.assertVerdict(self.judge(world, 'new'), 'block', ['MALICIOUS'])

    def test_existing_pin_is_recognized_when_the_old_file_cannot_be_resolved(self):
        # 기존 파일은 lib 때문에 충돌하고, 요청이 lib을 바꾸면서 충돌이 풀린다.
        world = World(
            {'web': {'1.0': ['lib>=2']}, 'lib': {'1.0': [], '2.0': []}},
            [advisory('GHSA-1', 'web', ('introduced', '0'))])
        verdict = self.judge(world, 'lib==2.0', content='web==1.0\nlib==1.0')
        self.assertVerdict(verdict, 'pass', [])
        self.assertExisting(verdict, [('web', ['GHSA-1'])])

    def test_recent_release(self):
        uploaded = (timezone.now() - timedelta(days=2)).isoformat()
        world = World({'web': {'1.0': []}, 'new': {'1.0': []}}, uploaded=uploaded)
        self.assertVerdict(self.judge(world, 'new'), 'review', ['TOO_NEW'])

    def test_similar_name(self):
        Package.objects.create(
            name='requests', normalized_name='requests', download_rank=1, source_url='https://pypi.org/',
            collected_at=timezone.now())
        world = World({'web': {'1.0': []}, 'reqvests': {'1.0': []}})
        self.assertVerdict(self.judge(world, 'reqvests'), 'review', ['SIMILAR_NAME'])

    def test_lookup_failure_is_unknown_not_pass(self):
        catalog = {'web': {'1.0': []}, 'new': {'1.0': []}}
        for broken in ('osv_down', 'pypi_down'):
            world = World(catalog)
            setattr(world, broken, True)
            with self.subTest(broken):
                self.assertVerdict(self.judge(world, 'new'), 'unknown', ['LOOKUP_FAILED'])
        self.assertVerdict(
            self.judge(World(catalog), 'new', 'web==1.0\n-r other.txt'), 'unknown', ['LOOKUP_FAILED'])

    def test_package_without_wheel_is_unknown(self):
        world = World({'web': {'1.0': []}, 'old': {'1.0': []}}, without_wheel=['old'])
        verdict = self.judge(world, 'old==1.0')
        self.assertVerdict(verdict, 'unknown', ['NO_WHEEL'])
        self.assertEqual({env['status'] for env in verdict['environments']}, {'unknown'})

    def test_advisory_that_cannot_be_judged_is_unknown(self):
        record = advisory('GHSA-1', 'alpha')
        record['affected'][0]['ranges'] = [{'type': 'SEMVER', 'events': [{'introduced': '0'}]}]
        verdict = self.judge(World({'web': {'1.0': []}, 'alpha': {'1.0': []}}, [record]), 'alpha')
        self.assertVerdict(verdict, 'unknown', ['LOOKUP_FAILED'])
        self.assertEqual(verdict['reasons'][0]['evidence_ids'], ['GHSA-1'])

    def test_unreadable_project_file_is_unknown(self):
        verdict = self.judge(World({'alpha': {'1.0': []}}), 'alpha', content='web==1.0\n' * 101)
        self.assertVerdict(verdict, 'unknown', ['LOOKUP_FAILED'])

    def test_strictest_verdict_wins(self):
        world = World({'web': {'1.0': []}, 'new': {'1.0': ['web>=2']}})
        world.osv_down = True
        self.assertVerdict(self.judge(world, 'new'), 'review', ['CONFLICT', 'LOOKUP_FAILED'])

    def test_request_replaces_the_line_of_the_same_package(self):
        world = World({'web': {'1.0': [], '2.0': []}})
        self.assertVerdict(self.judge(world, 'web==2.0'), 'pass', [])

    def test_unusable_requirement_is_a_validation_error(self):
        for requirement in ('', '# x', '-r x.txt', 'https://x.io/a.whl', 'a=1', 'a\nb', 'a' * 300):
            with self.subTest(requirement), fake_api(lambda *_: response(500, {})) as calls:
                with self.assertRaises(ValidationError):
                    evaluate_request(self.project, None, requirement)
                self.assertEqual(calls, [])

    def test_alternatives_are_offered_unless_the_request_passes(self):
        for name in ('alpha', 'beta'):
            Package.objects.create(
                name=name, normalized_name=name, summary='JSON web token', latest_version='1.0',
                osv_status='no_known_vulnerabilities', source_url='https://example.com', collected_at=timezone.now())
        for index in range(8):
            Package.objects.create(
                name=f'filler{index}', normalized_name=f'filler{index}', summary=f'subject{index}',
                source_url='https://example.com', collected_at=timezone.now())
        catalog = {'web': {'1.0': []}, 'alpha': {'1.0': []}}
        self.assertEqual(self.judge(World(catalog), 'alpha')['alternatives'], [])
        verdict = self.judge(World(catalog, [advisory('GHSA-1', 'alpha', ('introduced', '0'))]), 'alpha')
        self.assertEqual([item['package'] for item in verdict['alternatives']], ['beta'])
        self.assertEqual(set(verdict['alternatives'][0]), {'package', 'score'})


@needs_uv
class UnpinnedTests(TestCase):
    def setUp(self):
        self.project = make_project()

    def analyse(self, content, world):
        with world.running():
            return run_analysis(self.project, DependencyFile.objects.create(
                project=self.project, raw_content=content, content_sha256='0' * 64, source='upload'))

    def test_unpinned_lines_are_judged_by_the_version_that_would_be_installed(self):
        world = World(
            {'demo': {'1.0': [], '2.0': []}, 'other': {'1.0': []}},
            [advisory('GHSA-demo', 'demo', ('introduced', '2.0'))])
        run = self.analyse('demo>=1.0\nother\n', world)
        self.assertEqual(run.unpinned, [
            {'line_number': 1, 'package': 'demo', 'specifier': '>=1.0', 'version': '2.0',
             'security_status': 'affected', 'evidence_ids': ['GHSA-demo'], 'complete': True,
             'aliases': {'GHSA-demo': []}},
            {'line_number': 2, 'package': 'other', 'specifier': '', 'version': '1.0',
             'security_status': 'no_known_vulnerabilities', 'evidence_ids': [], 'complete': True,
             'aliases': {}},
        ])
        self.assertEqual({item.security_status for item in run.items.all()}, {'not_evaluated'})

    def test_failed_lookup_is_unknown_not_clean(self):
        world = World({'demo': {'1.0': []}})
        world.osv_down = True
        run = self.analyse('demo\n', world)
        self.assertEqual([entry['security_status'] for entry in run.unpinned], ['unknown'])

    def test_unresolvable_line_is_unknown_without_a_version(self):
        run = self.analyse('demo>=9\n', World({'demo': {'1.0': []}}))
        self.assertEqual(
            [(entry['version'], entry['security_status']) for entry in run.unpinned], [('', 'unknown')])


@needs_uv
class ComparisonTests(TestCase):
    def setUp(self):
        self.project = make_project()
        self.world = World(
            {'demo': {'1.0': [], '2.0': []}, 'other': {'1.0': []}, 'gone': {'1.0': []}},
            [advisory('GHSA-old', 'demo', ('introduced', '0'), ('fixed', '2.0')),
             advisory('GHSA-new', 'demo', ('introduced', '2.0')),
             advisory('GHSA-same', 'other', ('introduced', '0')),
             advisory('GHSA-gone', 'gone', ('introduced', '0'))])

    def analyse(self, content):
        with self.world.running():
            return run_analysis(self.project, add_file(self.project, content))

    def kinds(self, result):
        return {
            kind: [(entry['package'], entry['osv_ids']) for entry in result[kind]]
            for kind in ('new', 'resolved', 'remaining', 'unconfirmed')
        }

    def test_first_run_has_nothing_to_compare(self):
        self.assertIsNone(compare(self.analyse('demo==1.0\n')))

    def test_changes_since_the_previous_run(self):
        first = self.analyse('demo==1.0\nother\ngone==1.0\n')
        result = compare(self.analyse('demo==2.0\nother\n'))
        self.assertEqual(result['run_id'], first.pk)
        self.assertEqual(self.kinds(result), {
            'new': [('demo', ['GHSA-new'])],
            'resolved': [('demo', ['GHSA-old']), ('gone', ['GHSA-gone'])],
            'remaining': [('other', ['GHSA-same'])],
            'unconfirmed': [],
        })
        self.assertTrue(result['resolved'][1]['removed'])

    def test_failed_lookup_is_never_reported_as_resolved(self):
        self.analyse('demo==1.0\n')
        self.world.osv_down = True
        self.assertEqual(self.kinds(compare(self.analyse('demo==1.0\n'))), {
            'new': [], 'resolved': [], 'remaining': [], 'unconfirmed': [('demo', ['GHSA-old'])]})
