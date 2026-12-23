from datetime import timedelta
from unittest.mock import patch

from django.test import override_settings
from django.utils import timezone

from community.models import Comment, Post, PostLike, PostView
from community.tests import LIST, CommunityTestCase

PROXY = {'SECURE_PROXY_SSL_HEADER': ('HTTP_X_FORWARDED_PROTO', 'https')}


class PostViewCountTest(CommunityTestCase):
    def open(self, **headers):
        response = self.client.get(self.url, **headers)
        self.assertEqual(response.status_code, 200, response.data)
        return response.data['view_count']

    def test_member_is_counted_once(self):
        self.login(self.other)
        self.assertEqual([self.open(), self.open(REMOTE_ADDR='10.0.0.9')], [1, 1])
        self.login(self.author)
        self.assertEqual([self.open(), self.open()], [2, 2])

    def test_guest_is_counted_once_per_address_and_browser(self):
        first = {'REMOTE_ADDR': '10.0.0.1', 'HTTP_USER_AGENT': 'A'}
        self.assertEqual([self.open(**first), self.open(**first)], [1, 1])
        self.assertEqual(self.open(**{**first, 'REMOTE_ADDR': '10.0.0.2'}), 2)
        self.assertEqual(self.open(**{**first, 'HTTP_USER_AGENT': 'B'}), 3)

    def test_forwarded_address_is_used_only_behind_a_proxy(self):
        self.assertEqual([self.open(HTTP_X_FORWARDED_FOR=ip) for ip in ['1.1.1.1', '2.2.2.2']], [1, 1])
        PostView.objects.all().delete()
        with override_settings(**PROXY):
            addresses = ['1.1.1.1, 10.0.0.1', '1.1.1.1, 10.0.0.2', '2.2.2.2, 10.0.0.1']
            self.assertEqual([self.open(HTTP_X_FORWARDED_FOR=ip) for ip in addresses], [1, 1, 2])

    def test_address_and_user_are_not_stored(self):
        self.open(REMOTE_ADDR='10.0.0.1', HTTP_USER_AGENT='Browser')
        self.login(self.other)
        self.open()
        for view in PostView.objects.all():
            self.assertRegex(view.viewer_key, r'\A[0-9a-f]{64}\Z')

    def test_same_viewer_arriving_at_the_same_time_is_counted_once(self):
        self.login(self.other)
        self.open()
        # 다른 요청이 방금 저장해, 확인할 때는 없었지만 저장할 때는 있는 상황
        real_get, calls = PostView.objects.none().__class__.get, []

        def get(queryset, *args, **kwargs):
            if queryset.model is PostView and not calls:
                calls.append(1)
                raise PostView.DoesNotExist
            return real_get(queryset, *args, **kwargs)
        with patch('django.db.models.query.QuerySet.get', get):
            self.assertEqual(self.open(), 1)
        self.assertEqual((calls, PostView.objects.count()), ([1], 1))

    def test_only_opening_the_post_counts(self):
        self.login(self.author)
        self.client.get(LIST)
        self.client.head(self.url)
        self.assertEqual(self.client.patch(self.url, {'title': '수정'}, format='json').data['view_count'], 0)
        self.assertEqual(self.client.get(f'{LIST}9999/').status_code, 404)
        self.assertEqual(PostView.objects.count(), 0)

    def test_opening_does_not_change_the_edited_time(self):
        before = self.post.updated_at
        self.open()
        self.post.refresh_from_db()
        self.assertEqual(self.post.updated_at, before)

    def test_list_has_all_counts_without_multiplying(self):
        Comment.objects.bulk_create([Comment(post=self.post, author=self.other, body='c') for _ in range(3)])
        PostLike.objects.bulk_create([PostLike(post=self.post, user=user) for user in (self.author, self.other)])
        PostView.objects.bulk_create([PostView(post=self.post, viewer_key=str(i)) for i in range(4)])
        with self.assertNumQueries(2):
            post = self.client.get(LIST).data['results'][0]
        self.assertEqual((post['view_count'], post['like_count'], post['comment_count']), (4, 2, 3))

    def test_client_cannot_set_the_count(self):
        self.login(self.author)
        body = {'title': 't', 'body': 'b', 'view_count': 99}
        self.assertEqual(self.client.post(LIST, body, format='json').data['view_count'], 0)

    def test_sort_by_views_then_newest(self):
        for title, days, views in [('많음', 3, 2), ('적음', 2, 1), ('최신', -1, 0)]:
            post = Post.objects.create(author=self.author, title=title, body='jwt')
            Post.objects.filter(pk=post.pk).update(created_at=timezone.now() - timedelta(days=days))
            PostView.objects.bulk_create([PostView(post=post, viewer_key=str(i)) for i in range(views)])
        response = self.client.get(LIST, {'sort': 'views'})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([p['title'] for p in response.data['results']], ['많음', '적음', '최신', '설치 기록'])
        titles = [p['title'] for p in self.client.get(LIST, {'sort': 'views', 'q': 'jwt'}).data['results']]
        self.assertEqual(titles, ['많음', '적음', '최신'])
