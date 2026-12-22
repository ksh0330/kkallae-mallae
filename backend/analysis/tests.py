from datetime import datetime
from itertools import product

import requests
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from packages.models import Package
from packages.testing import fake_api, response
from projects.models import DependencyFile
from projects.services import create_project
from vulnerabilities.models import Vulnerability

from .lookup import check_lines
from .models import AnalysisItem, AnalysisRun, Finding
from .requirements_parser import RequirementsFileError, parse_requirements
from .services import evaluate_request, run_analysis


class RequirementsParserTests(SimpleTestCase):
    def one(self, text):
        lines = parse_requirements(text)
        self.assertEqual(len(lines), 1, lines)
        return lines[0]

    def test_pinned_requirement(self):
        line = self.one('Django_Rest.Framework[extra1]==3.16.1 ; python_version >= "3.9"  # API')
        self.assertEqual(line.input_status, 'valid')
        self.assertEqual(line.package_name, 'Django_Rest.Framework')
        self.assertEqual(line.normalized_name, 'django-rest-framework')
        self.assertEqual(line.extras, ('extra1',))
        self.assertEqual(line.specifier, '==3.16.1')
        self.assertEqual(line.pinned_version, '3.16.1')
        self.assertEqual(line.environment_marker, 'python_version >= "3.9"')

    def test_only_exact_versions_count_as_pinned(self):
        for text in ('django', 'django>=4.2', 'django==4.*', 'django~=4.2', 'django==4.2,!=4.3'):
            with self.subTest(text):
                line = self.one(text)
                self.assertEqual(line.input_status, 'version_not_pinned')
                self.assertEqual(line.pinned_version, '')

    def test_comments_and_blank_lines_are_skipped_but_keep_line_numbers(self):
        lines = parse_requirements('\ufeff# head\r\n\r\ndjango==5.2\r\n   # tail\r\nrequests==2.32.0\r\n')
        self.assertEqual([(l.line_number, l.normalized_name) for l in lines], [(3, 'django'), (5, 'requests')])

    def test_options_urls_and_local_paths_are_unsupported(self):
        for text in (
            '-r other.txt', '-e .', '--index-url https://example.com/simple', '-e git+https://x.io/a.git',
            'demo @ https://example.com/demo.whl', 'https://example.com/demo.tar.gz', 'git+ssh://git@x.io/a.git',
            './demo', '../demo', '.', 'demo/', 'C:\\work\\demo', 'demo-1.0-py3-none-any.whl', 'demo-1.0.tar.gz',
            'demo==1.0 --config-settings=a=b',
        ):
            with self.subTest(text):
                line = self.one(text)
                self.assertEqual(line.input_status, 'unsupported')
                self.assertEqual((line.normalized_name, line.pinned_version), ('', ''))

    def test_invalid_line_does_not_stop_the_rest(self):
        bad, good = parse_requirements('django=4.2\nrequests==2.32.0')
        self.assertEqual((bad.input_status, bad.normalized_name), ('parse_error', ''))
        self.assertEqual(good.input_status, 'valid')

    def test_hashes_and_continuations_belong_to_one_requirement(self):
        text = 'django==5.2 \\\n    --hash=sha256:aa \\\n    --hash=sha256:bb\nrequests==2.32.0'
        first, second = parse_requirements(text)
        self.assertEqual((first.line_number, first.input_status, first.pinned_version), (1, 'valid', '5.2'))
        self.assertEqual(second.line_number, 4)

    def test_url_credentials_are_masked_in_stored_text(self):
        for text in (
            '--index-url https://user:s3cret@example.com/simple',
            'demo @ https://s3cret@example.com/demo.whl',
            'demo @ https://example.com/demo.whl?token=s3cret',
            'demo==1.0  # https://user:s3cret@example.com',
        ):
            with self.subTest(text):
                raw = self.one(text).raw_line
                self.assertNotIn('s3cret', raw)
                self.assertIn('example.com', raw)

    def test_deeply_nested_marker_is_a_parse_error(self):
        depth = 5000
        text = 'demo==1.0 ; ' + '(' * depth + 'os_name == "nt"' + ')' * depth
        self.assertEqual(self.one(text).input_status, 'parse_error')

    def test_values_longer_than_the_columns_are_parse_errors(self):
        for text in ('a' * 201 + '==1.0', 'demo==1.' + '1' * 100):
            self.assertEqual(self.one(text).input_status, 'parse_error')

    def test_file_limits(self):
        self.assertEqual(len(parse_requirements('a==1\n' * 100)), 100)
        with self.assertRaises(RequirementsFileError) as caught:
            parse_requirements('a==1\n' * 101)
        self.assertEqual(caught.exception.code, 'too_many_lines')
        with self.assertRaises(RequirementsFileError) as caught:
            parse_requirements('# ' + '가' * 40_000)
        self.assertEqual(caught.exception.code, 'file_too_large')


MODIFIED = '2026-01-01T00:00:00Z'


class FakeServices:
    """demo 1.0만 있는 PyPI와, 지정한 취약점을 돌려주는 OSV."""

    def __init__(self, osv_ids=(), fixed='2.0', pypi=200, osv=200):
        self.osv_ids, self.fixed, self.pypi, self.osv = osv_ids, fixed, pypi, osv

    def __call__(self, method, url, body):
        if '/pypi/' in url:
            if self.pypi == 'timeout':
                raise requests.ReadTimeout()
            files = [{'packagetype': 'bdist_wheel', 'yanked': False}]
            return response(self.pypi, {'info': {'name': 'demo', 'version': '1.0'}, 'releases': {'1.0': files}})
        if self.osv != 200:
            if self.osv == 'timeout':
                raise requests.ReadTimeout()
            return response(self.osv, {})
        if method == 'POST':
            vulns = [{'id': i, 'modified': MODIFIED} for i in self.osv_ids]
            # 실제 OSV처럼 해석할 수 없는 범위는 버전 지정 조회에서 빠진다.
            hidden = self.fixed == 'unreadable'
            return response(200, {'results': [
                {} if hidden and 'version' in q else {'vulns': vulns} for q in body['queries']
            ]})
        osv_id = url.rsplit('/', 1)[1]
        return response(200, {'id': osv_id, 'modified': MODIFIED, 'affected': [{
            'package': {'ecosystem': 'PyPI', 'name': 'demo'},
            'ranges': [{'type': 'ECOSYSTEM', 'events': [{'introduced': '0'}, {'fixed': self.fixed}]}],
        }]})


class CheckLinesTests(TestCase):
    def check(self, services, text='demo==1.0'):
        with fake_api(services) as self.calls:
            return check_lines(parse_requirements(text))

    def assertState(self, services, query, security, error='', text='demo==1.0'):
        item, = self.check(services, text)
        self.assertEqual((item.query_status, item.security_status, item.error_code), (query, security, error))
        return item

    def test_no_known_vulnerabilities_requires_every_lookup_to_succeed(self):
        item = self.assertState(FakeServices(), 'success', 'no_known_vulnerabilities')
        self.assertEqual(item.release.version, '1.0')
        self.assertIsNotNone(item.checked_at)

    def test_affected(self):
        item = self.assertState(FakeServices(['GHSA-1']), 'success', 'affected')
        self.assertEqual([f.osv_id for f in item.findings], ['GHSA-1'])

    def test_only_undecidable_vulnerabilities(self):
        self.assertState(FakeServices(['PYSEC-1'], fixed='unreadable'), 'success', 'unknown')

    def test_missing_package_or_version_is_not_reported_as_clean(self):
        self.assertState(FakeServices(pypi=404), 'success', 'unknown', 'package_not_found')
        self.assertState(FakeServices(), 'success', 'unknown', 'version_not_found', text='demo==9.9')

    def test_removed_malicious_package_is_still_found(self):
        item = self.assertState(FakeServices(['MAL-1'], pypi=404), 'success', 'affected', 'package_not_found')
        self.assertEqual(item.findings[0].record_type, 'malicious_package')

    def test_osv_failure(self):
        self.assertState(FakeServices(osv=500), 'failed', 'unknown', 'osv_failed')
        self.assertState(FakeServices(osv='timeout'), 'failed', 'unknown', 'osv_timeout')

    def test_pypi_failure(self):
        self.assertState(FakeServices(pypi=500), 'partial', 'unknown', 'pypi_check_failed')
        self.assertState(FakeServices(['GHSA-1'], pypi='timeout'), 'partial', 'affected', 'pypi_check_failed')

    def test_both_fail(self):
        self.assertState(FakeServices(pypi=500, osv=500), 'failed', 'unknown', 'osv_failed')

    def test_lines_without_a_pinned_version_are_not_queried(self):
        items = self.check(FakeServices(['GHSA-1']), 'demo>=1.0\n-r x.txt\ndemo=1')
        self.assertEqual(self.calls, [])
        for item in items:
            self.assertEqual(
                (item.query_status, item.security_status, item.checked_at), ('not_queried', 'not_evaluated', None))

    def test_order_is_kept_and_a_repeated_package_is_queried_once(self):
        items = self.check(FakeServices(), 'demo==1.0\n-r x.txt\nDemo==1.0')
        self.assertEqual([i.line.line_number for i in items], [1, 2, 3])
        self.assertEqual(sum('/pypi/' in url for url in self.calls), 1)
        self.assertEqual(items[2].security_status, 'no_known_vulnerabilities')


def make_project(username='owner', **values):
    user = get_user_model().objects.create_user(username=username, email=f'{username}@example.com')
    return create_project(user, **{
        'name': 'demo', 'python_version': '3.11.9', 'platforms': ['windows', 'macos'], **values})


class AnalysisModelTests(TestCase):
    def setUp(self):
        self.run_record = AnalysisRun.objects.create(project=make_project())

    def item(self, line_number=1, **values):
        return AnalysisItem.objects.create(
            analysis_run=self.run_record, line_number=line_number, raw_line='demo==1.0', **values)

    def test_only_documented_state_combinations_can_be_saved(self):
        allowed = {
            ('valid', 'not_queried', 'not_evaluated'),
            ('valid', 'success', 'affected'), ('valid', 'success', 'unknown'),
            ('valid', 'success', 'no_known_vulnerabilities'),
            ('valid', 'partial', 'affected'), ('valid', 'partial', 'unknown'),
            ('valid', 'failed', 'unknown'),
            ('version_not_pinned', 'not_queried', 'not_evaluated'),
            ('unsupported', 'not_queried', 'not_evaluated'),
            ('parse_error', 'not_queried', 'not_evaluated'),
        }
        saved = set()
        states = product(
            AnalysisItem.InputStatus.values, AnalysisItem.QueryStatus.values, AnalysisItem.SecurityStatus.values)
        for number, state in enumerate(states, 1):
            try:
                with transaction.atomic():
                    self.item(number, input_status=state[0], query_status=state[1], security_status=state[2])
                saved.add(state)
            except IntegrityError:
                pass
        self.assertEqual(saved, allowed)

    def test_an_item_with_an_error_cannot_claim_no_known_vulnerabilities(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.item(
                input_status='valid', query_status='success', security_status='no_known_vulnerabilities',
                error_code='version_not_found')

    def test_vulnerability_with_history_cannot_be_deleted(self):
        record = Vulnerability.objects.create(
            osv_id='GHSA-1', alias_group_id='GHSA-1', modified_at=timezone.now(),
            source_url='https://osv.dev/', collected_at=timezone.now())
        item = self.item(input_status='valid', query_status='success', security_status='affected')
        finding = Finding.objects.create(analysis_item=item, vulnerability=record, judgement='affected')
        self.assertEqual(finding.response_status, 'open')
        with self.assertRaises(ProtectedError):
            record.delete()


class RunAnalysisTests(TestCase):
    def setUp(self):
        self.project = make_project()

    def analyse(self, content='Django==5.2\n-r x.txt\n'):
        self.file = DependencyFile.objects.create(project=self.project, raw_content=content)
        return run_analysis(self.project, self.file)

    def test_snapshot_and_lines_are_saved(self):
        package = Package.objects.create(
            name='Django', normalized_name='django', source_url='https://pypi.org/', collected_at=timezone.now())
        run = self.analyse()
        run.refresh_from_db()
        self.assertEqual((run.project, run.dependency_file), (self.project, self.file))
        self.assertEqual(run.snapshot_content, self.file.raw_content)
        self.assertEqual(run.environment, {'python_version': '3.11.9', 'platforms': ['windows', 'macos']})
        self.assertIsNotNone(run.completed_at)
        first, second = run.items.all()
        self.assertEqual((first.package, first.pinned_version, first.input_status), (package, '5.2', 'valid'))
        self.assertEqual((second.line_number, second.input_status, second.package), (2, 'unsupported', None))

    def test_example_version_does_not_claim_that_anything_was_checked(self):
        with fake_api(lambda *_: response(500, {})) as calls:
            run = self.analyse()
        self.assertEqual(calls, [])
        self.assertEqual(run.status, 'partial')
        self.assertEqual(set(run.items.values_list('security_status', flat=True)), {'not_evaluated'})
        self.assertFalse(Finding.objects.exists())

    def test_plans_follow_the_contract(self):
        plans = self.analyse().plans
        self.assertEqual([plan['strategy'] for plan in plans], ['keep_major', 'resolve_all'])
        for plan in plans:
            self.assertEqual(set(plan), {'strategy', 'status', 'changes', 'remaining', 'environments'})
            self.assertEqual([e['platform'] for e in plan['environments']], ['windows', 'macos'])
        self.assertEqual(set(plans[0]['changes'][0]), {'package', 'from', 'to', 'direct', 'major'})

    def test_previous_run_is_the_last_finished_run_of_the_same_project(self):
        other = make_project('other')
        run_analysis(other, DependencyFile.objects.create(project=other, raw_content='a==1'))
        first = self.analyse()
        self.assertIsNone(first.previous_run)
        self.assertEqual(self.analyse('a==1\n' * 101).status, 'failed')
        self.assertEqual(self.analyse().previous_run, first)

    def test_file_that_cannot_be_analysed_is_recorded_as_failed(self):
        run = self.analyse('a==1\n' * 101)
        self.assertEqual((run.status, run.error_code, run.plans), ('failed', 'too_many_lines', []))
        self.assertFalse(run.items.exists())

    def test_file_of_another_project_is_rejected(self):
        other = make_project('other')
        file = DependencyFile.objects.create(project=other, raw_content='a==1')
        for call in (lambda: run_analysis(self.project, file), lambda: evaluate_request(self.project, file, 'a')):
            with self.assertRaises(ValueError):
                call()
        self.assertFalse(AnalysisRun.objects.exists())


class EvaluateRequestTests(TestCase):
    def test_example_follows_the_contract(self):
        project = make_project()
        file = DependencyFile.objects.create(project=project, raw_content='a==1')
        for dependency_file in (file, None):  # 파일을 올리기 전에도 패키지를 요청할 수 있다
            verdict = evaluate_request(project, dependency_file, 'python-jose')
            self.assertEqual(set(verdict), {
                'schema_version', 'requirement', 'verdict', 'reasons', 'environments', 'alternatives', 'checked_at'})
            self.assertEqual((verdict['schema_version'], verdict['requirement']), (1, 'python-jose'))
            self.assertEqual(verdict['verdict'], 'review')
            self.assertEqual(set(verdict['reasons'][0]), {'code', 'package', 'message', 'evidence_ids'})
            self.assertEqual(verdict['environments'], [
                {'python_version': '3.11.9', 'platform': 'windows', 'status': 'resolved'},
                {'python_version': '3.11.9', 'platform': 'macos', 'status': 'resolved'},
            ])
            self.assertIsNotNone(datetime.fromisoformat(verdict['checked_at']).tzinfo)

    def test_results_do_not_share_state(self):
        project = make_project()
        evaluate_request(project, None, 'a')['reasons'].clear()
        self.assertTrue(evaluate_request(project, None, 'a')['reasons'])
