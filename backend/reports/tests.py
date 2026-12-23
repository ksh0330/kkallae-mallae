from datetime import UTC, datetime
from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from analysis.models import AnalysisItem, AnalysisRun, Finding
from analysis.tests.helpers import make_project
from projects.models import ProjectMember
from vulnerabilities.models import Vulnerability

ENVIRONMENTS = [{'python_version': '3.11.9', 'platform': 'windows', 'status': 'resolved'}]


class ReportTestCase(APITestCase):
    def setUp(self):
        self.project = make_project()
        self.client.force_authenticate(self.project.owner)

    def run_with(self, **values):
        return AnalysisRun.objects.create(**{
            'project': self.project, 'status': 'completed', 'completed_at': timezone.now(),
            'environment': {'python_version': '3.11.9', 'platforms': ['windows', 'macos']}, **values})

    def item(self, run, name='web', **values):
        return AnalysisItem.objects.create(**{
            'analysis_run': run, 'line_number': run.items.count() + 1, 'raw_line': f'{name}==1.0',
            'package_name': name, 'normalized_name': name, 'specifier': '==1.0', 'pinned_version': '1.0',
            'input_status': 'valid', 'query_status': 'success',
            'security_status': 'no_known_vulnerabilities', **values})

    def finding(self, item, osv_id, judgement='affected', severity='', **evidence):
        Vulnerability.objects.create(
            osv_id=osv_id, alias_group_id=osv_id, modified_at=timezone.now(), collected_at=timezone.now(),
            source_url=f'https://osv.dev/vulnerability/{osv_id}')
        return Finding.objects.create(
            analysis_item=item, vulnerability_id=osv_id, judgement=judgement, severity=severity, evidence=evidence)

    def url(self, run):
        return f'/api/analyses/{run.pk}/report/'

    def report(self, run):
        response = self.client.get(self.url(run))
        self.assertEqual(response.status_code, 200)
        return response.content.decode('utf-8')


class ReportAccessTests(ReportTestCase):
    def assertError(self, response, status, code):
        self.assertEqual((response.status_code, response.json()['error']['code']), (status, code))

    def test_report_is_downloaded_as_a_markdown_file(self):
        run = self.run_with(completed_at=datetime(2026, 12, 22, 23, 30, tzinfo=UTC))
        for accept in ('*/*', 'text/markdown'):
            with self.subTest(accept=accept):
                response = self.client.get(self.url(run), HTTP_ACCEPT=accept)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response['Content-Type'], 'text/markdown; charset=utf-8')
                self.assertEqual(
                    response['Content-Disposition'], 'attachment; filename="kkallae-demo-2026-12-23.md"')

    def test_file_name_keeps_korean_and_drops_unusable_characters(self):
        run = self.run_with(completed_at=datetime(2026, 12, 23, tzinfo=UTC))
        for name, expected in [('여행 일정: 공유/1', '여행-일정-공유-1'), ('a"\r\nX: y', 'a-X-y'), ('///', 'project')]:
            with self.subTest(name=name):
                self.project.name = name
                self.project.save()
                header = self.client.get(self.url(run))['Content-Disposition']
                self.assertIn(quote(f'kkallae-{expected}-2026-12-23.md'), header)

    def test_only_members_can_download(self):
        run = self.run_with()
        users = get_user_model().objects
        member = users.create_user(username='member', email='member@example.com')
        ProjectMember.objects.create(project=self.project, user=member)
        self.client.force_authenticate(member)
        self.assertEqual(self.client.get(self.url(run)).status_code, 200)

        self.client.force_authenticate(users.create_user(username='stranger', email='stranger@example.com'))
        self.assertError(self.client.get(self.url(run)), 404, 'NOT_FOUND')
        self.assertError(self.client.get('/api/analyses/99999/report/'), 404, 'NOT_FOUND')
        self.client.force_authenticate(None)
        self.assertError(self.client.get(self.url(run)), 401, 'AUTHENTICATION_REQUIRED')

    def test_report_is_read_only(self):
        run = self.run_with()
        self.assertError(self.client.post(self.url(run)), 405, 'METHOD_NOT_ALLOWED')


class ReportContentTests(ReportTestCase):
    def test_overview_shows_when_and_where_it_was_analysed(self):
        completed_at = datetime(2026, 12, 23, 0, 30, tzinfo=UTC)
        text = self.report(self.run_with(completed_at=completed_at))
        self.assertIn('# 의존성 분석 보고서: demo\n', text)
        self.assertIn('- 분석 시각: 2026-12-23 09:30 (KST)', text)
        self.assertIn('- 분석 환경: Python 3.11.9, Windows, macOS', text)
        self.assertIn('공개된 취약점 목록(OSV)과 비교한 결과입니다.', text)
        self.assertNotRegex(text, '안전|보증|보장')

    def test_records_of_one_vulnerability_are_grouped_with_the_highest_severity(self):
        run = self.run_with()
        item = self.item(run, security_status='affected')
        self.finding(item, 'GHSA-1', severity='HIGH', summary='요청 위조', aliases=['CVE-1'], fixed_versions=['1.1'])
        self.finding(item, 'PYSEC-1', aliases=['CVE-1'], fixed_versions=['1.1', '2.0'])
        text = self.report(run)
        self.assertIn('패키지 1개 중 1개에서 알려진 취약점을 찾았습니다.', text)
        self.assertIn('| web | 1.0 | 취약점 발견 | 1개 |', text)
        self.assertIn('- **높음** 요청 위조', text)
        self.assertEqual(text.count('고친 버전 후보:'), 1)
        self.assertIn('고친 버전 후보: 1.1, 2.0', text)
        self.assertIn('[GHSA-1](https://osv.dev/vulnerability/GHSA-1)', text)
        self.assertIn('[PYSEC-1](https://osv.dev/vulnerability/PYSEC-1)', text)
        self.assertIn('CVE-1', text)

    def test_finding_without_details_says_so(self):
        run = self.run_with(status='partial')
        self.finding(self.item(run, security_status='unknown'), 'GHSA-1', judgement='unknown')
        text = self.report(run)
        self.assertIn('- **심각도 정보 없음** 요약이 제공되지 않은 취약점입니다.', text)
        self.assertIn('등록된 고친 버전이 없습니다', text)
        self.assertIn('이 버전이 해당하는지 확인하지 못했습니다', text)
        self.assertIn('| web | 1.0 | 미확인 | 해당 여부 미확인 1개 |', text)

    def test_failed_lookup_is_not_reported_as_no_vulnerability(self):
        run = self.run_with(status='partial')
        self.item(run, query_status='failed', security_status='unknown', error_code='osv_timeout')
        text = self.report(run)
        self.assertIn('| web | 1.0 | 미확인 | 확인하지 못함 |', text)
        self.assertIn('취약점 조회 시간이 초과되었습니다', text)
        self.assertIn('1개는 확인하지 못했습니다.', text)
        self.assertNotIn('0개', text)

    def test_partial_lookup_keeps_the_found_count_and_the_warning(self):
        run = self.run_with(status='partial')
        item = self.item(run, query_status='partial', security_status='affected', error_code='osv_failed')
        self.finding(item, 'GHSA-1')
        self.assertIn('| web | 1.0 | 취약점 발견 | 1개, 일부 미확인 |', self.report(run))

    def test_unpinned_and_unreadable_lines_are_explained(self):
        run = self.run_with(status='partial')
        skipped = {'query_status': 'not_queried', 'security_status': 'not_evaluated', 'pinned_version': ''}
        self.item(run, specifier='>=1', input_status='version_not_pinned', **skipped)
        self.item(run, '', raw_line='-e ./local', specifier='', input_status='unsupported', **skipped)
        text = self.report(run)
        self.assertIn('| web | >=1 | 조회하지 않음 | 확인하지 못함 |'.replace('>', '\\>'), text)
        self.assertIn('버전이 정해지지 않아', text)
        self.assertIn('| -e ./local | - | 조회하지 않음 |', text)

    def test_unpinned_lines_use_the_same_verdict_as_the_screen(self):
        entry = {'specifier': '>=1', 'aliases': {}, 'complete': True}
        run = self.run_with(status='partial', unpinned=[
            {**entry, 'line_number': 1, 'package': 'pillow', 'version': '11.0', 'security_status': 'affected',
             'evidence_ids': ['GHSA-1', 'PYSEC-1']},
            {**entry, 'line_number': 1, 'package': 'pillow', 'version': '12.0', 'evidence_ids': [],
             'security_status': 'no_known_vulnerabilities'},
            {**entry, 'line_number': 2, 'package': 'web', 'version': '2.0', 'evidence_ids': [],
             'security_status': 'no_known_vulnerabilities'},
            {**entry, 'line_number': 3, 'package': 'idna', 'version': '', 'evidence_ids': [],
             'security_status': 'unknown', 'complete': False},
        ])
        for name in ('Pillow', 'web', 'idna'):
            self.item(run, name, specifier='', pinned_version='', input_status='version_not_pinned',
                      query_status='not_queried', security_status='not_evaluated')
        text = self.report(run)
        self.assertIn('패키지 3개 중 1개에서 알려진 취약점을 찾았습니다. 1개는 확인하지 못했습니다.', text)
        self.assertIn('| Pillow | - | 취약점 발견 | 11.0: 취약점 1개, 12.0: 찾지 못함 |', text)
        self.assertIn('| web | - | 버전 미고정 | 2.0: 찾지 못함 |', text)
        self.assertIn('| idna | - | 미확인 | 확인하지 못함 |', text)
        self.assertIn('### pillow 11.0 (버전 미고정, 지금 설치되는 버전)', text)
        self.assertIn('[PYSEC-1](https://osv.dev/vulnerability/PYSEC-1)', text)
        self.assertNotIn('조회하지 않음', text)

    def test_failed_run_shows_the_reason_instead_of_a_result(self):
        text = self.report(self.run_with(status='failed', error_code='no_requirements'))
        self.assertIn('- 상태: 분석 실패', text)
        self.assertIn('파일에 분석할 패키지가 없습니다.', text)
        self.assertNotIn('찾지 못했습니다', text)

    def test_plans_list_changes_and_remaining_vulnerabilities(self):
        run = self.run_with(plans=[
            {'strategy': 'keep_major', 'status': 'resolved', 'environments': ENVIRONMENTS, 'changes': [],
             'remaining': [
                 {'package': 'idna', 'version': '2.7', 'judgement': 'affected', 'evidence_ids': ['GHSA-9']},
                 {'package': 'idna', 'version': '2.7', 'judgement': 'unknown', 'evidence_ids': ['GHSA-8']}]},
            {'strategy': 'resolve_all', 'status': 'resolved', 'environments': ENVIRONMENTS, 'remaining': [],
             'changes': [{'package': 'web', 'from': '1.0', 'to': '2.0', 'direct': True, 'major': True},
                         {'package': 'idna', 'from': '2.7', 'to': '2.8', 'direct': False, 'major': False}]},
        ])
        self.item(run)
        keep, resolve = self.report(run).split('### 주 버전 유지')[1].split('### 취약점 최소화')
        self.assertIn('바꿀 버전이 없습니다.', keep)
        self.assertIn('적용해도 남는 취약점 1개, 해당 여부를 확인하지 못한 취약점 1개', keep)
        self.assertIn('- idna 2.7: GHSA-9', keep)
        self.assertIn('- idna 2.7: GHSA-8 (해당 여부 미확인)', keep)
        self.assertIn('| web | 1.0 | 2.0 | 주 버전이 바뀜 |', resolve)
        self.assertIn('| idna | 2.7 | 2.8 | 파일에 없지만 같이 설치됨 |', resolve)
        self.assertIn('- Windows, Python 3.11.9: 같이 설치 가능', resolve)
        self.assertIn('남은 취약점을 찾지 못했습니다.', resolve)

    def test_unresolved_plan_does_not_claim_nothing_remains(self):
        for status in ('unknown', 'conflict'):
            with self.subTest(status=status):
                text = self.report(self.run_with(plans=[{
                    'strategy': 'keep_major', 'status': status, 'changes': [], 'remaining': [],
                    'environments': []}]))
                self.assertNotIn('남은 취약점을 찾지 못했습니다.', text)
                self.assertNotIn('바꿀 버전이 없습니다.', text)
                self.assertIn('남은 취약점을 확인하지 못했습니다.', text)

    def test_outside_text_cannot_change_the_document(self):
        self.project.name = 'a\n# 가짜 | <b>'
        self.project.save()
        run = self.run_with()
        item = self.item(run, security_status='affected')
        self.finding(item, 'GHSA-1', summary='![x](http://evil) `code`\n\n## 가짜 제목 <script>')
        text = self.report(run)
        self.assertIn('# 의존성 분석 보고서: a \\# 가짜 \\| \\<b\\>\n', text)
        self.assertNotIn('\n## 가짜', text)
        self.assertIn(r'!\[x\](http://evil) \`code\`', text)
        self.assertNotRegex(text, r'(?<!\\)<')
