from collections import Counter
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from community.models import Comment, Post, PostLike, PostView
from community.seed_data import LURKERS, POSTS, USERS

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
        call_command('loaddata', 'legacy_examples', verbosity=0)
        old = set(Post.objects.values_list('pk', flat=True))
        self.seed()
        self.assertEqual(Post.objects.count(), len(POSTS))
        self.assertTrue(old <= set(Post.objects.values_list('pk', flat=True)))
        self.assertFalse(Post.objects.filter(title__startswith='[예시]').exists())
        self.assertFalse(Comment.objects.filter(body__endswith='(예시 댓글)').exists())
        self.assertFalse(User.objects.filter(username__startswith='예시사용자').exists())

    def test_refuses_to_use_a_real_account(self):
        User.objects.create_user('someone', 'fixture-example-3@example.com', 'pw-1234-abcd')
        with self.assertRaises(CommandError):
            self.seed()
        self.assertFalse(Post.objects.exists())
