from collections import Counter
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from community.models import Comment, Post, PostLike, PostView
from community.seed_data import LURKERS, POSTS, USERS
from config.banned_words import check_banned_words

User = get_user_model()


class SeedCommunityTest(TestCase):
    def seed(self):
        call_command('seed_community', verbosity=0, stdout=StringIO())

    def counts(self):
        return tuple(model.objects.count() for model in (User, Post, Comment, PostLike, PostView))

    def test_seeds_once_and_keeps_user_rows(self):
        real = User.objects.create_user('real', 'real@example.org', 'pw-1234-abcd')
        mine = Post.objects.create(author=real, title='내 글', body='b')
        self.seed()
        first = self.counts()
        self.seed()
        self.assertEqual(self.counts(), first)
        self.assertEqual((first[0], first[1]), (len(USERS) + len(LURKERS) + 1, len(POSTS) + 1))
        mine.refresh_from_db()
        self.assertEqual((mine.title, mine.body), ('내 글', 'b'))
        self.assertFalse(any(user.has_usable_password() for user in User.objects.exclude(pk=real.pk)))
        kinds = Counter(Post.objects.exclude(pk=mine.pk).values_list('outcome', flat=True))
        self.assertEqual(set(kinds), {'question', 'info', 'conflict', 'security'})
        self.assertTrue(all(count >= 5 for count in kinds.values()), kinds)

    def test_turns_old_examples_into_seed_posts(self):
        old_user = User.objects.create_user('예시사용자1', 'fixture-example-1@example.com')
        old = Post.objects.create(
            author=old_user, title='[예시] ' + POSTS[0]['legacy_title'],
            body='옛 내용\n\n(예시 글입니다. 실제 사용자의 후기가 아닙니다.)')
        self.seed()
        self.assertEqual(Post.objects.count(), len(POSTS))
        old.refresh_from_db()
        self.assertEqual((old.title, old.author.username), (POSTS[0]['title'], USERS[0][1]))

    def test_rewrites_seeded_rows_without_adding(self):
        self.seed()
        first = self.counts()
        post = Post.objects.get(title=POSTS[0]['title'])
        comment = post.comments.order_by('pk').first()
        Post.objects.filter(pk=post.pk).update(title='이전 제목', body='이전 내용')
        Comment.objects.filter(pk=comment.pk).update(body='이전 댓글')
        real = User.objects.create_user('real', 'real@example.org', 'pw-1234-abcd')
        mine = Comment.objects.create(post=post, author=real, body='직접 쓴 댓글')
        self.seed()
        users, posts, comments, *rest = self.counts()
        self.assertEqual((users - 1, posts, comments - 1, *rest), first)
        mine.refresh_from_db()
        self.assertEqual(mine.body, '직접 쓴 댓글')
        post.refresh_from_db()
        comment.refresh_from_db()
        self.assertEqual((post.title, comment.body), (POSTS[0]['title'], POSTS[0]['comments'][0][1]))

    def test_shows_no_example_marks(self):
        self.seed()
        texts = [*User.objects.values_list('username', flat=True), *Comment.objects.values_list('body', flat=True),
                 *(f'{post.title} {post.body}' for post in Post.objects.all())]
        self.assertFalse([text for text in texts if any(mark in text for mark in ('시연', '예시 글', '예시 댓글', '예시사용자'))])
        for text in texts:
            check_banned_words(text)
            self.assertNotIn('·', text)

    def test_refuses_to_use_a_real_account(self):
        User.objects.create_user('someone', 'fixture-example-3@example.com', 'pw-1234-abcd')
        with self.assertRaises(CommandError):
            self.seed()
        self.assertFalse(Post.objects.exists())
