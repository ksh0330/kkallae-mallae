"""주소만 바꿔 남의 자료를 보거나 고칠 수 없는지, 로그인하지 않고 쓸 수 없는지 모든 API 주소로 확인한다.

주소는 urls.py에서 읽으므로 새 API를 만들면 함께 확인된다. 새 경로 변수는 IDS에 더한다.
"""

import re

from django.contrib.auth import get_user_model
from django.core import serializers
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from analysis.models import AnalysisRun
from community.models import Comment, Post, PostLike
from config.tests_contract import api_views
from packages.models import Package
from projects.models import DependencyFile, PackageRequest, Project, ProjectMember
from projects.services import add_dependency_file
from projects.tests import make_project, make_user

METHODS = ('get', 'post', 'put', 'patch', 'delete')
# 로그인하지 않고 쓸 수 있는 것은 가입과 로그인뿐이다.
PUBLIC_WRITES = {('post', '/api/accounts/register/'), ('post', '/api/accounts/login/')}
SAVED = (
    get_user_model(), Token, Project, ProjectMember, DependencyFile, AnalysisRun, PackageRequest, Post, Comment,
    PostLike,
)


def make_request(project, user):
    return PackageRequest.objects.create(
        project=project, requester=user, raw_text='web', requirement='web', purpose='x', verdict='pass',
        verdict_detail={'reasons': [], 'environments': []})


class AccessTests(APITestCase):
    def setUp(self):
        self.owner, self.member, self.outsider = (make_user(name) for name in ('owner', 'member', 'outsider'))
        self.project = make_project(self.owner)
        ProjectMember.objects.create(project=self.project, user=self.member)
        self.file = add_dependency_file(self.project, 'web==1\n')
        self.run = AnalysisRun.objects.create(project=self.project, dependency_file=self.file, status='completed')
        self.request = make_request(self.project, self.member)
        self.post = Post.objects.create(author=self.owner, title='글', body='내용')
        self.comment = Comment.objects.create(post=self.post, author=self.owner, body='댓글')
        Package.objects.create(
            name='web', normalized_name='web', source_url='https://example.com', collected_at=timezone.now())
        Token.objects.create(user=self.owner)
        self.ids = {
            'project_id': self.project.pk, 'file_id': self.file.pk, 'request_id': self.request.pk,
            'analysis_id': self.run.pk, 'post_id': self.post.pk, 'comment_id': self.comment.pk, 'name': 'web',
        }

    def routes(self):
        """(경로 변수 이름들, 채운 주소, 뷰가 받는 메서드들)"""
        for route, view in api_views():
            names = re.findall(r'<(?:\w+:)?(\w+)>', route)
            url = '/' + re.sub(r'<(?:\w+:)?(\w+)>', lambda match: str(self.ids[match[1]]), route)
            yield names, url, [m for m in METHODS if hasattr(view, m) and m in view.http_method_names]

    def saved(self):
        return [serializers.serialize('json', model.objects.order_by('pk')) for model in SAVED]

    def assert_blocked(self, response, *codes):
        self.assertIn(response.status_code, codes, response.content.decode()[:300])

    def test_anonymous_cannot_write_anywhere(self):
        before, checked = self.saved(), 0
        for _, url, methods in self.routes():
            for method in set(methods) - {'get'}:
                if (method, url) in PUBLIC_WRITES:
                    continue
                with self.subTest(method=method, url=url):
                    self.assert_blocked(getattr(self.client, method)(url, {}, format='json'), 401)
                    checked += 1
        self.assertGreater(checked, 20)
        self.assertEqual(self.saved(), before)

    def test_outsider_gets_404_for_every_project_address(self):
        self.client.force_authenticate(self.outsider)
        before, checked = self.saved(), 0
        for names, url, methods in self.routes():
            if not {'project_id', 'analysis_id'} & set(names):
                continue
            for method in methods:
                with self.subTest(method=method, url=url):
                    self.assert_blocked(getattr(self.client, method)(url), 404)
                    checked += 1
        self.assertGreater(checked, 20)
        self.assertEqual(self.saved(), before)

    def test_valid_bodies_do_not_get_an_outsider_through(self):
        self.client.force_authenticate(self.outsider)
        base, before = f'/api/projects/{self.project.pk}/', self.saved()
        for method, url, body in [
            ('patch', base, {'name': '바꿈'}),
            ('post', f'{base}members/', {'username': 'outsider'}),
            ('post', f'{base}analyses/', {'dependency_file': self.file.pk}),
            ('post', f'{base}package-requests/', {'raw_text': 'web', 'purpose': 'x'}),
            ('patch', f'{base}package-requests/{self.request.pk}/', {'status': 'rejected'}),
        ]:
            with self.subTest(url=url):
                self.assert_blocked(getattr(self.client, method)(url, body, format='json'), 404)
        file = SimpleUploadedFile('requirements.txt', b'web==2\n')
        self.assert_blocked(self.client.post(f'{base}dependency-files/', {'file': file}, format='multipart'), 404)
        # 주소가 아니라 쿼리나 본문으로 남의 자료를 가리키는 경우
        self.assert_blocked(self.client.get('/api/packages/web/alternatives/', {'project': self.project.pk}), 404)
        for url, body in [
            ('explanations/', {'target': 'analysis', 'id': self.run.pk}),
            ('explanations/', {'target': 'package_request', 'id': self.request.pk}),
            ('package-ideas/', {'text': '로그인', 'project': self.project.pk}),
        ]:
            with self.subTest(url=url, body=body):
                self.assert_blocked(self.client.post(f'/api/ai/{url}', body, format='json'), 404)
        self.assertEqual(self.client.get('/api/projects/').json(), [])
        self.assertEqual(self.saved(), before)

    def test_ids_of_another_project_do_not_work_under_my_own_project(self):
        mine = make_project(self.outsider)
        self.ids['project_id'] = mine.pk  # 파일과 요청의 번호는 남의 프로젝트의 것이다
        self.client.force_authenticate(self.outsider)
        before, checked = self.saved(), 0
        for names, url, methods in self.routes():
            if 'project_id' not in names or len(names) < 2:
                continue
            for method in methods:
                body = {'status': 'approved', 'decision_note': ''} if method == 'patch' else {}
                with self.subTest(method=method, url=url):
                    self.assert_blocked(getattr(self.client, method)(url, body, format='json'), 404)
                    checked += 1
        self.assertGreaterEqual(checked, 4)
        response = self.client.post(
            f'/api/projects/{mine.pk}/analyses/', {'dependency_file': self.file.pk}, format='json')
        self.assert_blocked(response, 400)
        response = self.client.post(
            f'/api/projects/{mine.pk}/recommendations/pins/',
            {'dependency_file': self.file.pk, 'use_ai': False}, format='json')
        self.assert_blocked(response, 400)
        self.assertEqual(self.saved(), before)

    def test_member_cannot_do_what_only_the_owner_may(self):
        self.client.force_authenticate(self.member)
        base, before = f'/api/projects/{self.project.pk}/', self.saved()
        self.assertEqual(self.client.get(base).status_code, 200)
        self.assert_blocked(self.client.patch(base, {'name': '바꿈'}, format='json'), 403)
        self.assert_blocked(self.client.delete(base), 403)
        self.assert_blocked(self.client.post(f'{base}members/', {'username': 'outsider'}, format='json'), 403)
        self.assert_blocked(self.client.get(f'{base}member-candidates/', {'q': 'outsider'}), 403)
        self.assertEqual(self.saved(), before)

    def test_posts_and_comments_change_only_by_their_author(self):
        self.client.force_authenticate(self.outsider)
        url, before = f'/api/community/posts/{self.post.pk}/', self.saved()
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assert_blocked(self.client.patch(url, {'title': '바꿈'}, format='json'), 403)
        self.assert_blocked(self.client.delete(url), 403)
        self.assert_blocked(self.client.delete(f'{url}comments/{self.comment.pk}/'), 403)
        self.assert_blocked(self.client.patch(f'{url}comments/{self.comment.pk}/', {'body': '바꿈'}, format='json'), 403)
        self.assertEqual(self.saved(), before)

    def test_account_changes_apply_only_to_the_logged_in_user(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.patch(
            '/api/accounts/me/', {'id': self.owner.pk, 'username': '새이름'}, format='json')
        self.assertEqual((response.status_code, response.json()['id']), (200, self.outsider.pk))
        self.assert_blocked(self.client.patch('/api/accounts/me/', {'username': 'owner'}, format='json'), 400)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.username, 'owner')
        self.assertTrue(Token.objects.filter(user=self.owner).exists())

    def test_author_and_requester_cannot_be_forged(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.post(
            '/api/community/posts/', {'title': '글', 'body': '내용', 'author': self.owner.pk}, format='json')
        self.assertEqual((response.status_code, response.json()['author']['username']), (201, 'outsider'))
        response = self.client.post('/api/projects/', {
            'name': 'x', 'python_version': '3.12.9', 'platforms': ['windows'], 'owner': self.owner.pk}, format='json')
        self.assertEqual((response.status_code, response.json()['owner']['username']), (201, 'outsider'))
