import json
from datetime import timedelta
from unittest import mock

import requests
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from explanations.ideas import InvalidIdea, parse_packages, parse_personal, parse_projects
from explanations.models import AIExplanation
from explanations.tests import KEY, ON, POST, reply
from projects.models import PackageRequest, Project, ProjectMember
from projects.services import add_dependency_file
from projects.tests import make_project
from projects.tests_api import ProjectAPITestCase
from projects.tests_starters import make_package

PROJECT_URL, PACKAGE_URL, USAGE_URL = '/api/ai/project-ideas/', '/api/ai/package-ideas/', '/api/ai/usage/'
PERSONAL_URL = '/api/ai/personal-ideas/'


def idea(**values):
    return {'name': '빵집 재고', 'description': '재고를 관리합니다.', 'features': ['재고 기록'],
            'packages': [{'name': 'Django', 'reason': '웹사이트 만들기'}], **values}


PROJECTS = {'ideas': [idea(packages=[
    {'name': 'Django', 'reason': '웹사이트 만들기'}, {'name': 'django', 'reason': '중복'},
    {'name': 'made-up-package', 'reason': '지어낸 이름'}])]}
PACKAGES = {'packages': [{'name': 'django', 'reason': '웹사이트'}, {'name': 'Pillow', 'reason': '사진 줄이기'},
                         {'name': 'made-up-package', 'reason': '지어낸 이름'}]}


class ParseIdeasTest(SimpleTestCase):
    def parse(self, *ideas):
        return parse_projects(json.dumps({'ideas': ideas}))['ideas']

    def test_drops_bad_entries_and_limits_counts(self):
        parsed = self.parse(
            'x', idea(name=''), idea(description='https://evil.test'),
            idea(features=['가' * 101, 3, '이 앱은 안전합니다.', ' 재고\n기록 ', *'abcdefg'],
                 packages=[{'name': 'a b'}, {'name': '--index-url'}, {'name': 3}, 'x', {'name': ' ok '}]))
        self.assertEqual(parsed, [idea(features=['재고 기록', *'abcd'], packages=[{'name': 'ok', 'reason': ''}])])
        self.assertEqual(len(self.parse(*[idea()] * 5)), 3)

    def test_personal_ideas_need_a_reason(self):
        good = idea(why='여행 기록을 이어 쓸 수 있습니다.')
        parsed = parse_personal(json.dumps({'ideas': [idea(), idea(why='https://evil.test'), *[good] * 6]}))
        self.assertEqual(parsed, {'ideas': [good] * 5})
        self.assertNotIn('why', self.parse(good)[0])
        with self.assertRaises(InvalidIdea):
            parse_personal(json.dumps({'ideas': [idea()]}))

    def test_rejects_answers_without_ideas(self):
        for answer in ['글', '[]', '{}', '{"ideas": []}', '{"ideas": 3}', '{"ideas": [{}]}']:
            with self.subTest(answer=answer), self.assertRaises(InvalidIdea):
                parse_projects(answer)
        for answer in ['{}', '{"packages": []}', '{"packages": [{"name": "../x"}]}']:
            with self.subTest(answer=answer), self.assertRaises(InvalidIdea):
                parse_packages(answer)


@override_settings(**ON)
class IdeaAPITest(ProjectAPITestCase):
    def setUp(self):
        super().setUp()
        make_package('Django', summary='web')
        make_package('pillow')
        self.client.force_authenticate(self.owner)

    def ask(self, url=PROJECT_URL, body=None, **post):
        with mock.patch(POST, **(post or {'return_value': reply(PROJECTS)})) as sent:
            response = self.client.post(url, body or {'text': '빵집 재고 관리'}, format='json')
        self.assertNotIn(KEY, response.content.decode())
        self.assertNotIn('secret-model', response.content.decode())
        return response, sent

    def test_suggests_projects_with_known_packages_only(self):
        before = Project.objects.count()
        response, sent = self.ask()
        self.assertEqual(response.status_code, 200)
        [result] = response.data['ideas']
        self.assertEqual((result['name'], result['features']), ('빵집 재고', ['재고 기록']))
        self.assertEqual([(item['name'], item['reason']) for item in result['packages']], [('Django', '웹사이트 만들기')])
        self.assertEqual(json.loads(sent.call_args.kwargs['json']['messages'][1]['content']), {'text': '빵집 재고 관리'})
        self.assertNotIn('owner', json.dumps(sent.call_args.kwargs['json'], ensure_ascii=False))
        self.assertEqual((Project.objects.count(), PackageRequest.objects.count()), (before, 0))

    def ask_personal(self, user, body=None, **post):
        self.client.force_authenticate(user)
        post = post or {'return_value': reply({'ideas': [
            {**PROJECTS['ideas'][0], 'why': '이미 쓰는 패키지를 살릴 수 있습니다.'}]})}
        response, sent = self.ask(PERSONAL_URL, body or {'interests': []}, **post)
        messages = sent.call_args.kwargs['json']['messages'] if sent.called else None
        return response, messages and json.loads(messages[1]['content'])

    def test_personal_ideas_use_only_projects_the_user_belongs_to(self):
        Project.objects.filter(pk=self.project.pk).update(name='우리 팀 여행', description='여행\n기록')
        add_dependency_file(self.project, '# 비밀 메모\nDjango==5.2\n')
        hidden = make_project(self.outsider)
        Project.objects.filter(pk=hidden.pk).update(name='남의 비밀 프로젝트', description='비밀')
        add_dependency_file(hidden, 'pillow==1.0\n')
        for user in [self.owner, self.member]:
            with self.subTest(user=user.username):
                AIExplanation.objects.all().delete()
                response, evidence = self.ask_personal(user, {'interests': ['여행']})
                self.assertEqual(evidence, {'projects': [
                    {'name': '우리 팀 여행', 'description': '여행 기록', 'packages': ['django']}]})
                [result] = response.data['ideas']
                self.assertEqual(result['why'], '이미 쓰는 패키지를 살릴 수 있습니다.')
                self.assertEqual([item['name'] for item in result['packages']], ['Django'])
                self.assertEqual(self.client.get(PERSONAL_URL).data['projects'], ['우리 팀 여행'])
        # 팀에서 나가면 그 프로젝트는 바로 근거에서 빠진다.
        ProjectMember.objects.filter(user=self.member).delete()
        self.assertEqual(self.ask_personal(self.member)[0].status_code, 400)
        self.assertEqual(self.client.get(PERSONAL_URL).data['projects'], [])
        self.assertEqual(
            [item['name'] for item in self.ask_personal(self.outsider)[1]['projects']], ['남의 비밀 프로젝트'])

    def test_personal_ideas_from_interests(self):
        interests = self.client.get(PERSONAL_URL).data['interests']
        response, evidence = self.ask_personal(self.outsider, {'interests': [interests[1], interests[0], interests[1]]})
        self.assertEqual((response.status_code, evidence), (200, {'interests': sorted(interests[:2])}))
        self.assertEqual(self.client.get(USAGE_URL).data['used'], 1)
        for body in [{'interests': []}, {'interests': ['없는 분야']}, {'interests': '여행'}]:
            with self.subTest(body=body):
                response, evidence = self.ask_personal(self.outsider, body)
                self.assertEqual((response.status_code, evidence), (400, None))
                self.assertIn('interests', response.data['error']['details'])
        self.assertEqual(self.client.get(USAGE_URL).data['used'], 1)
        with override_settings(AI_EXPLANATION_USER_DAILY_LIMIT=1), self.assertLogs('django.request', 'ERROR'):
            response, evidence = self.ask_personal(self.outsider, {'interests': [interests[2]]})
            self.assertEqual((response.status_code, evidence), (503, None))
            self.assertEqual(response.data['error']['code'], 'AI_LIMIT_EXCEEDED')
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(PERSONAL_URL).status_code, 401)
        self.assertEqual(self.client.post(PERSONAL_URL, {}).status_code, 401)

    def test_suggests_packages_not_already_in_the_project(self):
        add_dependency_file(self.project, '# 비밀 메모\nDjango==5.2\n')
        response, sent = self.ask(PACKAGE_URL, {'text': '사진 올리기', 'project': self.project.pk},
                                  return_value=reply(PACKAGES))
        self.assertEqual([item['name'] for item in response.data['packages']], ['pillow'])
        content = sent.call_args.kwargs['json']['messages'][1]['content']
        self.assertEqual(json.loads(content), {'text': '사진 올리기', 'current_packages': ['django']})
        response, _ = self.ask(PACKAGE_URL, {'text': '사진 올리기'}, return_value=reply(PACKAGES))
        self.assertEqual([item['name'] for item in response.data['packages']], ['Django', 'pillow'])

    def test_permissions_and_validation(self):
        self.assertEqual(self.ask(PACKAGE_URL, {'text': '사진', 'project': 99999})[0].status_code, 404)
        for body in [{'text': ''}, {'text': ' a '}, {'text': '가' * 501}, {'text': '사진', 'project': 'x'}]:
            with self.subTest(body=body):
                response, sent = self.ask(PACKAGE_URL, body)
                self.assertEqual(response.status_code, 400)
                sent.assert_not_called()
        self.client.force_authenticate(self.outsider)
        response, sent = self.ask(PACKAGE_URL, {'text': '사진', 'project': self.project.pk})
        self.assertEqual(response.status_code, 404)
        sent.assert_not_called()
        self.client.force_authenticate(None)
        for url in [PROJECT_URL, PACKAGE_URL]:
            self.assertEqual(self.ask(url)[0].status_code, 401)
        self.assertEqual(self.client.get(USAGE_URL).status_code, 401)

    def test_failures_are_503(self):
        for post, code in [
            ({'side_effect': requests.ReadTimeout()}, 'AI_TIMEOUT'),
            ({'return_value': reply(status=500)}, 'AI_UNAVAILABLE'),
            ({'return_value': reply({'ideas': []})}, 'AI_INVALID_RESPONSE'),
        ]:
            with self.subTest(code=code), self.assertLogs('django.request', 'ERROR'):
                response, _ = self.ask(**post)
                self.assertEqual((response.status_code, response.data['error']['code']), (503, code))
        self.assertEqual(self.ask()[0].status_code, 200)

    def test_same_text_is_reused_and_all_features_share_the_limit(self):
        self.ask()
        _, sent = self.ask(body={'text': '  빵집  재고 관리 '})
        sent.assert_not_called()
        with override_settings(AI_EXPLANATION_USER_DAILY_LIMIT=2):
            self.assertEqual(self.client.get(USAGE_URL).data['remaining'], 1)
            self.ask(PACKAGE_URL, return_value=reply(PACKAGES))
            with self.assertLogs('django.request', 'ERROR'):
                response, sent = self.ask(body={'text': '다른 서비스'})
            self.assertEqual((response.status_code, response.data['error']['code']), (503, 'AI_LIMIT_EXCEEDED'))
            self.assertIn('직접 입력', response.data['error']['message'])
            sent.assert_not_called()
            self.assertEqual(self.ask()[0].status_code, 200)  # 저장된 제안은 한도와 관계없이 다시 볼 수 있다
            self.client.force_authenticate(self.member)
            self.assertEqual(self.ask(body={'text': '다른 서비스'})[0].status_code, 200)

    def test_service_limit_has_its_own_message(self):
        self.ask()
        with override_settings(AI_EXPLANATION_DAILY_LIMIT=1), self.assertLogs('django.request', 'ERROR'):
            self.client.force_authenticate(self.member)
            response, _ = self.ask(body={'text': '다른 서비스'})
            self.assertIn('사용이 많아', response.data['error']['message'])
            usage = self.client.get(USAGE_URL).data
            self.assertEqual((usage['used'], usage['is_service_full']), (0, True))

    def test_usage_counts_only_today(self):
        usage = self.client.get(USAGE_URL).data
        resets_at = usage.pop('resets_at')
        self.assertTrue(timedelta(0) < resets_at - timezone.now() <= timedelta(days=1))
        self.assertEqual(usage, {
            'enabled': True, 'own_key_enabled': True, 'limit': 20, 'used': 0, 'remaining': 20, 'next_at': None, 'is_service_full': False,
            'own_key': {'requests_today': 0, 'tokens_today': 0, 'days': []}})
        midnight = resets_at - timedelta(days=1)
        for number, created_at in enumerate([midnight - timedelta(seconds=1), midnight, midnight]):
            row = AIExplanation.objects.create(
                user=self.owner, evidence_key=str(number), prompt_version='1', status='failed')
            AIExplanation.objects.filter(pk=row.pk).update(created_at=created_at)
        usage = self.client.get(USAGE_URL).data
        self.assertEqual((usage['used'], usage['remaining'], usage['next_at']), (2, 18, usage['resets_at']))
