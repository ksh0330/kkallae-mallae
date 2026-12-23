from datetime import timedelta

from django.utils import timezone

from community.models import Comment, Post, PostLike
from community.tests import LIST, CommunityTestCase


class PostSortTest(CommunityTestCase):
    def setUp(self):
        super().setUp()
        self.post.delete()
        # 오래된 순서: 제목 일치, 좋아요 많음, 댓글 많음, 반응 없음
        self.add('jwt 제목', 4)
        liked = self.add('좋아요', 3)
        commented = self.add('댓글', 2)
        self.add('최신', 1)
        PostLike.objects.bulk_create([PostLike(post=liked, user=user) for user in (self.author, self.other)])
        PostLike.objects.create(post=commented, user=self.other)
        Comment.objects.bulk_create([Comment(post=commented, author=self.other, body='c') for _ in range(3)])

    def add(self, title, days):
        post = Post.objects.create(author=self.author, title=title, body='jwt', package=self.package)
        Post.objects.filter(pk=post.pk).update(created_at=timezone.now() - timedelta(days=days))
        return post

    def titles(self, **query):
        response = self.client.get(LIST, query)
        self.assertEqual(response.status_code, 200, response.data)
        return [post['title'] for post in response.data['results']]

    def test_sorts_by_likes_and_comments_then_newest(self):
        self.assertEqual(self.titles(sort='likes'), ['좋아요', '댓글', '최신', 'jwt 제목'])
        self.assertEqual(self.titles(sort='comments'), ['댓글', '최신', '좋아요', 'jwt 제목'])

    def test_default_is_newest_or_relevance_when_searching(self):
        newest = ['최신', '댓글', '좋아요', 'jwt 제목']
        relevant = ['jwt 제목', '최신', '댓글', '좋아요']
        for sort in [{}, {'sort': ''}, {'sort': 'relevance'}]:
            with self.subTest(sort=sort):
                self.assertEqual(self.titles(**sort), newest)
                self.assertEqual(self.titles(q='jwt', **sort), relevant)

    def test_sort_replaces_relevance_and_keeps_filters(self):
        self.add('다른 패키지', 0)
        Post.objects.filter(title='다른 패키지').update(package=None)
        query = {'q': 'jwt', 'package': 'pyyaml'}
        self.assertEqual(self.titles(sort='latest', **query), ['최신', '댓글', '좋아요', 'jwt 제목'])
        self.assertEqual(self.titles(sort='likes', **query), ['좋아요', '댓글', '최신', 'jwt 제목'])

    def test_page_links_keep_the_sort(self):
        Post.objects.bulk_create([Post(author=self.author, title=str(i), body='b') for i in range(20)])
        response = self.client.get(LIST, {'sort': 'likes'})
        self.assertIn('sort=likes', response.data['next'])
        pages = self.titles(sort='likes') + self.titles(sort='likes', page=2)
        self.assertEqual(len(set(pages)), 24)

    def test_unknown_sort_is_rejected(self):
        for value in ['popular', '-created_at', 'author__password']:
            with self.subTest(value=value):
                self.assert_error(self.client.get(LIST, {'sort': value}), 400, 'VALIDATION_ERROR', 'sort')
