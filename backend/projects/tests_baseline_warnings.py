from django.utils import timezone

from analysis.models import AnalysisItem, AnalysisRun, Finding
from packages.testing import fake_api, response
from projects.models import DependencyFile
from projects.tests_api import ProjectAPITestCase
from vulnerabilities.models import Vulnerability


class BaselineWarningTest(ProjectAPITestCase):
    def setUp(self):
        super().setUp()
        self.login(self.member)
        self.is_down = False
        self.enterContext(fake_api(self.pypi))

    def pypi(self, method, url, body):
        if self.is_down:
            return response(500)
        name = url.split('/')[-2]
        if name == 'nowhere':
            return response(404)
        return response(200, {'info': {'name': name, 'version': '2.0'}, 'releases': {'1.0': [], '2.0': []}})

    def file(self, content):
        return DependencyFile.objects.create(project=self.project, raw_content=content)

    def analyse(self, file, *items, unpinned=()):
        run = AnalysisRun.objects.create(
            project=self.project, dependency_file=file, status='partial', unpinned=list(unpinned))
        for number, (name, version, status, error) in enumerate(items, 1):
            item = AnalysisItem.objects.create(
                analysis_run=run, line_number=number, raw_line='x', package_name=name, normalized_name=name,
                specifier=f'=={version}' if version else '', pinned_version=version, security_status=status,
                error_code=error, input_status='valid' if version else 'version_not_pinned',
                query_status='success' if version else 'not_queried')
            if status == 'affected':
                Vulnerability.objects.get_or_create(osv_id='GHSA-1', defaults={
                    'alias_group_id': 'GHSA-1', 'modified_at': timezone.now(), 'collected_at': timezone.now(),
                    'source_url': 'https://osv.dev/vulnerability/GHSA-1'})
                Finding.objects.create(analysis_item=item, vulnerability_id='GHSA-1', judgement='affected')
        return run

    def export(self, kind='agents'):
        result = self.client.get(f'{self.detail}baseline/', {'type': kind})
        self.assertEqual(result.status_code, 200)
        return result.data

    def codes(self):
        return [(row['code'], row['line_number']) for row in self.export('constraints')['warnings']]

    def test_analysed_file_without_problems_has_no_warnings(self):
        self.analyse(self.file('web==1.0\n'), ('web', '1.0', 'no_known_vulnerabilities', ''))
        self.assertEqual(self.export()['warnings'], [])
        self.assertTrue(self.export()['is_analysed'])

    def test_analysed_file_lists_remaining_problems(self):
        self.analyse(
            self.file('web==1.0\nrequests==99.99.99\nidna==1.0\nflask\n'),
            ('web', '1.0', 'affected', ''), ('requests', '99.99.99', 'unknown', 'version_not_found'),
            ('idna', '1.0', 'unknown', 'osv_failed'), ('flask', '', 'not_evaluated', ''),
            unpinned=[{'line_number': 4, 'version': '3.0', 'security_status': 'affected', 'evidence_ids': ['GHSA-2']}])
        self.assertEqual(
            self.codes(), [('VULNERABLE', 1), ('NOT_FOUND', 2), ('UNCONFIRMED', 3), ('VULNERABLE', 4)])
        rows = self.export()['warnings']
        self.assertEqual(rows[0]['evidence_ids'], ['GHSA-1'])
        self.assertEqual((rows[3]['package'], rows[3]['version']), ('flask', '3.0'))

    def test_problems_of_unchanged_lines_stay_after_the_file_changes(self):
        old = self.file('web==1.0\nrequests==99.99.99\nidna==1.0\n')
        self.analyse(old, ('web', '1.0', 'affected', ''), ('requests', '99.99.99', 'unknown', 'version_not_found'),
                     ('idna', '1.0', 'affected', ''))
        self.file('# 승인\nweb==1.0\nrequests==99.99.99\nidna==2.0\njose==1.0\n')
        self.assertEqual(self.codes(), [('NOT_ANALYSED', None), ('VULNERABLE', 2), ('NOT_FOUND', 3)])
        data = self.export()
        self.assertFalse(data['is_analysed'])
        self.assertIn('- `web==1.0` (취약점이 있어 변경 필요)', data['content'])
        self.assertIn('- `requests==99.99.99` (PyPI에 없는 버전, 확인 필요)', data['content'])
        self.assertIn('- `idna==2.0`\n', data['content'])
        self.assertIn('지난 분석의 결과이다', data['content'])

    def test_missing_versions_are_found_before_the_first_analysis(self):
        self.file('web==99.0\nnowhere==1.0\nidna==1.0\nflask\n')
        self.assertEqual(self.codes(), [('NOT_ANALYSED', None), ('NOT_FOUND', 1), ('NOT_FOUND', 2)])

    def test_failed_lookup_does_not_claim_a_version_is_missing(self):
        self.is_down = True
        self.file('web==99.0\n')
        self.assertEqual(self.codes(), [('NOT_ANALYSED', None)])
