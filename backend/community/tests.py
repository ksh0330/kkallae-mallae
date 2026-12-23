from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from community.models import Comment, Post, PostLike
from packages.models import Package
from projects.tests import make_user
from vulnerabilities.models import Vulnerability

User = get_user_model()
LIST = '/api/community/posts/'


class CommunityTestCase(APITestCase):
    def setUp(self):
        self.author = make_user('author')
        self.other = make_user('other')
        now = timezone.now()
        self.package = Package.objects.create(name='PyYAML', normalized_name='pyyaml', collected_at=now)
        self.vulnerability = Vulnerability.objects.create(
            osv_id='GHSA-aaaa-bbbb-cccc', alias_group_id='x', modified_at=now, collected_at=now)
        self.post = Post.objects.create(
            author=self.author, title='설치 기록', body='본문', package=self.package, package_version='6.0')
        self.url = f'{LIST}{self.post.pk}/'

    def login(self, user):
        self.client.force_authenticate(user)

    def assert_error(self, response, status_code, code, field=None):
        self.assertEqual(response.status_code, status_code, response.data)
        self.assertEqual(response.data['error']['code'], code)
        if field:
            self.assertIn(field, response.data['error']['details'])


class PostAPITest(CommunityTestCase):
    def test_anyone_can_read_without_seeing_emails(self):
        Comment.objects.create(post=self.post, author=self.other, body='댓글')
        for url in [LIST, self.url]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertNotIn('@example.com', response.content.decode())
        self.assertEqual(response.data['package'], {'name': 'PyYAML', 'normalized_name': 'pyyaml'})
        self.assertEqual(response.data['author'], {'id': self.author.pk, 'username': 'author'})
        self.assertEqual([c['body'] for c in response.data['comments']], ['댓글'])
        self.assertFalse(response.data['is_liked'])

    def test_create_with_and_without_optional_fields(self):
        self.login(self.other)
        response = self.client.post(LIST, {'title': '제목', 'body': '본문'}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIsNone(response.data['package'])
        self.assertEqual((response.data['outcome'], response.data['comments']), ('', []))
        body = {
            'title': '제목', 'body': '<script>alert(1)</script>', 'package': 'pyYAML',
            'vulnerability': 'GHSA-aaaa-bbbb-cccc', 'package_version': '6.0.2', 'python_version': '3.11.9',
            'platforms': ['linux', 'windows'], 'outcome': 'workaround', 'author': self.author.pk,
        }
        response = self.client.post(LIST, body, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['author']['username'], 'other')
        self.assertEqual(response.data['body'], body['body'])
        for field in ['vulnerability', 'package_version', 'python_version', 'outcome']:
            self.assertEqual(response.data[field], body[field])

    def test_vulnerability_accepts_cve_number(self):
        now = timezone.now()
        make = lambda osv_id, **extra: Vulnerability.objects.create(
            osv_id=osv_id, alias_group_id='x', modified_at=now, collected_at=now, **extra)
        self.login(self.other)
        send = lambda value: self.client.post(LIST, {'title': 't', 'body': 'b', 'vulnerability': value}, format='json')
        cve = 'CVE-2024-0001'
        self.assert_error(send(cve), 400, 'VALIDATION_ERROR', 'vulnerability')
        # 하나씩 더할수록 앞의 것보다 먼저 고른다. 철회된 것, PYSEC, GHSA 순
        for record in [make('GHSA-0000-0000-0000', withdrawn_at=now), make('PYSEC-2024-1'), self.vulnerability]:
            record.aliases.create(alias=cve)
            for value in (cve, ' cve-2024-0001 '):
                response = send(value)
                self.assertEqual(response.status_code, 201, response.data)
                self.assertEqual(response.data['vulnerability'], record.pk)
        make('GHSA-zzzz-zzzz-zzzz').aliases.create(alias=cve)
        self.assertEqual(send(cve).data['vulnerability'], self.vulnerability.pk)
        for value in ('CVE-2024-9999', 'CVE-', 'PYSEC-2024-9'):
            self.assert_error(send(value), 400, 'VALIDATION_ERROR', 'vulnerability')

    def test_invalid_values(self):
        self.login(self.author)
        for field, value in [
            ('title', ' '), ('title', 'a' * 201), ('body', ''), ('body', 'a' * 10001),
            ('package', 'no-such-package'), ('package', 3), ('package', ['pyyaml']),
            ('vulnerability', 'GHSA-none'), ('vulnerability', {}), ('package_version', 'latest'),
            ('python_version', '2.7'), ('platforms', ['bsd']), ('outcome', 'safe'),
        ]:
            with self.subTest(field=field, value=value):
                body = {'title': 't', 'body': 'b', 'package': 'pyyaml', field: value}
                self.assert_error(self.client.post(LIST, body, format='json'), 400, 'VALIDATION_ERROR', field)
        response = self.client.post(LIST, {'title': 't', 'body': 'b', 'package_version': '1'}, format='json')
        self.assert_error(response, 400, 'VALIDATION_ERROR', 'package')

    def test_only_author_can_change(self):
        for user, status, code in [
            (None, 401, 'AUTHENTICATION_REQUIRED'), (self.other, 403, 'PERMISSION_DENIED'),
        ]:
            self.login(user)
            self.assert_error(self.client.patch(self.url, {'title': 'x'}, format='json'), status, code)
            self.assert_error(self.client.delete(self.url), status, code)
        self.login(None)
        self.assert_error(self.client.post(LIST, {}), 401, 'AUTHENTICATION_REQUIRED')
        self.login(self.author)
        response = self.client.patch(self.url, {'package': '', 'package_version': ''}, format='json')
        self.assertEqual((response.status_code, response.data['package']), (200, None))
        self.assertEqual(response.data['title'], '설치 기록')
        self.assert_error(self.client.put(self.url, {}), 405, 'METHOD_NOT_ALLOWED')
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assert_error(self.client.get(self.url), 404, 'NOT_FOUND')

    def test_filter_and_pagination(self):
        Post.objects.bulk_create([Post(author=self.other, title=str(i), body='b') for i in range(20)])
        response = self.client.get(LIST)
        self.assertEqual((response.data['count'], len(response.data['results'])), (21, 20))
        self.assertEqual([p['title'] for p in response.data['results'][:2]], ['19', '18'])
        self.assertNotIn('body', response.data['results'][0])
        self.assertEqual(len(self.client.get(LIST, {'page': 2}).data['results']), 1)
        self.assert_error(self.client.get(LIST, {'page': 3}), 404, 'NOT_FOUND')
        self.assertEqual(self.client.get(LIST, {'package': 'PyYaml'}).data['count'], 1)
        self.assertEqual(self.client.get(LIST, {'package': 'none'}).data['count'], 0)

    def test_list_query_count_does_not_grow(self):
        Post.objects.bulk_create(
            [Post(author=self.other, title=str(i), body='b', package=self.package,
                  vulnerability=self.vulnerability) for i in range(5)])
        with self.assertNumQueries(2):
            self.client.get(LIST)

    def test_catalog_deletion_keeps_post(self):
        self.package.delete()
        self.post.refresh_from_db()
        self.assertIsNone(self.post.package)
        self.login(self.author)
        self.assertEqual(self.client.patch(self.url, {'title': '수정'}, format='json').status_code, 200)


class CommentAPITest(CommunityTestCase):
    def test_create_and_delete_by_author_only(self):
        url = f'{self.url}comments/'
        self.assert_error(self.client.post(url, {'body': 'x'}), 401, 'AUTHENTICATION_REQUIRED')
        self.login(self.other)
        self.assert_error(self.client.post(url, {'body': ' '}), 400, 'VALIDATION_ERROR', 'body')
        self.assert_error(self.client.post(f'{LIST}9999/comments/', {'body': 'x'}), 404, 'NOT_FOUND')
        response = self.client.post(url, {'body': '댓글'})
        self.assertEqual((response.status_code, response.data['author']['username']), (201, 'other'))
        comment_url = f'{url}{response.data["id"]}/'
        self.login(self.author)
        self.assert_error(self.client.delete(comment_url), 403, 'PERMISSION_DENIED')
        self.login(self.other)
        wrong_post = Post.objects.create(author=self.other, title='t', body='b')
        self.assert_error(
            self.client.delete(f'{LIST}{wrong_post.pk}/comments/{response.data["id"]}/'), 404, 'NOT_FOUND')
        self.assertEqual(self.client.delete(comment_url).status_code, 204)
        self.assertFalse(Comment.objects.exists())


class PostLikeAPITest(CommunityTestCase):
    def test_repeated_calls_have_the_same_result(self):
        url = f'{self.url}like/'
        self.assert_error(self.client.put(url), 401, 'AUTHENTICATION_REQUIRED')
        Comment.objects.bulk_create([Comment(post=self.post, author=self.other, body='c') for _ in range(2)])
        PostLike.objects.create(post=self.post, user=self.author)
        self.login(self.other)
        for _ in range(2):
            response = self.client.put(url)
            self.assertEqual((response.status_code, response.data), (200, {'is_liked': True, 'like_count': 2}))
        detail = self.client.get(self.url).data
        self.assertEqual((detail['is_liked'], detail['like_count'], detail['comment_count']), (True, 2, 2))
        for _ in range(2):
            response = self.client.delete(url)
            self.assertEqual((response.status_code, response.data), (200, {'is_liked': False, 'like_count': 1}))
        self.assert_error(self.client.put(f'{LIST}9999/like/'), 404, 'NOT_FOUND')

    def test_like_is_unique(self):
        PostLike.objects.create(post=self.post, user=self.author)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PostLike.objects.create(post=self.post, user=self.author)


class CommunityFixtureTest(TestCase):
    def load(self):
        call_command('loaddata', 'community_examples', verbosity=0)

    def test_loads_into_empty_database_and_is_marked_as_example(self):
        self.load()
        self.assertEqual((Post.objects.count(), Comment.objects.count(), PostLike.objects.count()), (3, 3, 2))
        for post in Post.objects.all():
            self.assertTrue(post.title.startswith('[예시]') and '예시 글입니다.' in post.body)
            self.assertEqual(post.outcome, '')
            self.assertEqual([comment.body.endswith('(예시 댓글)') for comment in post.comments.all()], [True])
        for user in User.objects.all():
            self.assertFalse(user.has_usable_password())
            self.assertTrue(user.email.endswith('@example.com'))

    def test_keeps_existing_rows_and_can_be_loaded_again(self):
        post = Post.objects.create(author=make_user('real'), title='원래 글', body='원래 내용')
        for _ in range(2):
            self.load()
        post.refresh_from_db()
        self.assertEqual((post.title, post.body, post.author.username), ('원래 글', '원래 내용', 'real'))
        self.assertEqual((Post.objects.count(), Comment.objects.count(), PostLike.objects.count()), (4, 3, 2))


class RenameExampleAuthorsTest(TestCase):
    migration = import_module('community.migrations.0003_rename_example_authors')

    def load(self):
        call_command('loaddata', 'community_examples', verbosity=0)

    def names(self):
        return set(User.objects.values_list('username', flat=True))

    def test_loaded_examples_are_renamed_and_not_duplicated_by_loading_again(self):
        self.load()
        self.assertEqual(self.names(), {'예시사용자1', '예시사용자2'})
        before = list(Post.objects.order_by('pk').values_list('pk', 'author_id'))
        self.migration.backward(apps, None)
        self.assertEqual(self.names(), {'fixture-example-1', 'fixture-example-2'})  # 예전에 적재한 DB와 같은 상태
        for _ in range(2):
            self.migration.forward(apps, None)
            self.load()
        self.assertEqual(self.names(), {'예시사용자1', '예시사용자2'})
        self.assertEqual(list(Post.objects.order_by('pk').values_list('pk', 'author_id')), before)
        self.assertEqual((Comment.objects.count(), PostLike.objects.count()), (3, 2))

    def test_other_accounts_keep_their_names(self):
        User.objects.create_user('fixture-example-1', 'real@example.com')
        User.objects.create_user('fixture-example-2', 'fixture-example-2@example.com')
        User.objects.create_user('예시사용자2', 'taken@example.com')
        self.migration.forward(apps, None)
        self.assertEqual(self.names(), {'fixture-example-1', 'fixture-example-2', '예시사용자2'})


class RefreshExamplePostsTest(TestCase):
    migration = import_module('community.migrations.0004_refresh_example_posts')

    def setUp(self):
        """예전 예시 글을 적재한 DB와 같은 상태로 만든다."""
        call_command('loaddata', 'community_examples', verbosity=0)
        for _, old_title, old_body, title, _ in self.migration.POSTS:
            Post.objects.filter(title=title).update(title=old_title, body=old_body)
        for _, _, old_body, body in self.migration.COMMENTS:
            comments = Comment.objects.filter(body=body)
            comments.update(body=old_body) if old_body else comments.delete()

    def rows(self):
        return (
            sorted(Post.objects.values_list('author__email', 'title', 'body', 'created_at')),
            sorted(Comment.objects.values_list('author__email', 'post__title', 'body', 'created_at')),
            PostLike.objects.count())

    def test_result_is_the_same_as_loading_the_new_file(self):
        ids = set(Post.objects.values_list('pk', flat=True))
        self.migration.forward(apps, None)
        migrated = self.rows()
        self.assertEqual(set(Post.objects.values_list('pk', flat=True)), ids)
        call_command('loaddata', 'community_examples', verbosity=0)
        self.assertEqual(self.rows(), migrated)  # 다시 적재해도 늘거나 바뀌지 않는다
        self.assertEqual((len(migrated[0]), len(migrated[1]), migrated[2]), (3, 3, 2))

    def test_edited_and_user_written_rows_are_kept(self):
        user = make_user('real')
        edited, commented, _ = Post.objects.order_by('created_at')
        Post.objects.filter(pk=edited.pk).update(body='직접 고친 내용')
        example_comment = commented.comments.get()
        Comment.objects.filter(pk=example_comment.pk).update(body='직접 고친 댓글')
        Comment.objects.create(post=commented, author=user, body='사용자 댓글')
        _, old_title, old_body, _, _ = self.migration.POSTS[2]
        mine = Post.objects.create(author=user, title=old_title, body=old_body)
        self.migration.forward(apps, None)
        self.assertEqual(Post.objects.get(pk=edited.pk).title, self.migration.POSTS[0][1])
        self.assertEqual(Post.objects.get(pk=edited.pk).body, '직접 고친 내용')
        self.assertEqual(set(commented.comments.values_list('body', flat=True)), {'직접 고친 댓글', '사용자 댓글'})
        mine.refresh_from_db()
        self.assertEqual((mine.title, mine.body, mine.comments.count()), (old_title, old_body, 0))

    def test_empty_database_stays_empty(self):
        User.objects.all().delete()
        self.migration.forward(apps, None)
        self.assertEqual((Post.objects.count(), Comment.objects.count()), (0, 0))
