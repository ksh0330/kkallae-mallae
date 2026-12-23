from datetime import datetime, timedelta, timezone

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from community.models import Comment, Post, PostLike, PostView
from community.seed_data import LURKERS, POSTS, USERS
from packages.models import Package
from vulnerabilities.models import Vulnerability

User = get_user_model()
KST = timezone(timedelta(hours=9))
# 예전 community_examples fixture가 넣은 글과 댓글에 붙어 있던 표시
LEGACY_TITLE = '[예시] '
LEGACY_NOTE = '(예시 글입니다. 실제 사용자의 후기가 아닙니다.)'
LEGACY_COMMENT = '(예시 댓글)'


class Command(BaseCommand):
    help = '커뮤니티 시연용 계정, 글, 댓글을 넣는다. 다시 실행해도 늘지 않고 다른 사람의 글은 건드리지 않는다.'

    @transaction.atomic
    def handle(self, *args, **options):
        users = {number: self.user(number, name) for number, name in USERS}
        lurkers = [self.user(number, name) for number, name in enumerate(LURKERS, 101)]
        for data in POSTS:
            self.post(users, lurkers, data)
        self.stdout.write(self.style.SUCCESS(f'커뮤니티 시연 글 {len(POSTS)}개를 확인했습니다.'))

    def user(self, number, name):
        """로그인할 수 없는 예시 계정."""
        email = f'fixture-example-{number}@example.com'
        user = User.objects.filter(email=email).first()
        if user and user.has_usable_password():
            raise CommandError(f'{email}은 누군가 쓰는 계정이라 예시 글을 넣지 않았습니다.')
        while User.objects.filter(username=name).exclude(email=email).exists():
            name += '_'
        if user is None:
            return User.objects.create_user(username=name, email=email, password=None)
        if user.username != name:
            user.username = name
            user.save(update_fields=['username'])
        return user

    def post(self, users, lurkers, data):
        author = users[data['author']]
        day, hour, minute = data['at']
        written = datetime(2026, 12, day, hour, minute, tzinfo=KST)
        post = Post.objects.filter(author=author, title=data['title']).order_by('pk').first()
        legacy = None if post else Post.objects.filter(
            author=author, title=LEGACY_TITLE + data.get('legacy_title', data['title']),
            body__endswith=LEGACY_NOTE,
        ).order_by('pk').first()
        if post is None:
            package = Package.objects.filter(normalized_name=data.get('package', '')).first()
            fields = {
                'author': author, 'title': data['title'], 'body': data['body'], 'outcome': data['outcome'],
                'package': package,
                'package_version': data.get('package_version', '') if package else '',
                'vulnerability': Vulnerability.objects.filter(pk=data.get('vulnerability', '')).first(),
                'python_version': data.get('python_version', ''),
                'platform': ','.join(data.get('platforms', [])),
            }
            if legacy:
                Post.objects.filter(pk=legacy.pk).update(**fields)
                post = legacy
            else:
                post = Post.objects.create(**fields)
            # auto_now 필드는 update로 적는다.
            Post.objects.filter(pk=post.pk).update(created_at=written, updated_at=written)

        for index, (who, body, after, replies) in enumerate(data['comments']):
            old = post.comments.filter(
                author=users[who], parent=None, body__endswith=LEGACY_COMMENT).first() if index == 0 else None
            if old:
                Comment.objects.filter(pk=old.pk).update(body=body, created_at=written + timedelta(minutes=after))
            comment = self.comment(post, users[who], body, written + timedelta(minutes=after))
            for reply_who, reply_body, reply_after in replies:
                self.comment(post, users[reply_who], reply_body, written + timedelta(minutes=reply_after), comment)

        PostLike.objects.bulk_create(
            [PostLike(post=post, user=user)
             for user in [users[number] for number in data['likes']] + lurkers[:data.get('extra_likes', 0)]],
            ignore_conflicts=True)
        seeded = set(post.views.filter(viewer_key__startswith='seed-').values_list('viewer_key', flat=True))
        PostView.objects.bulk_create(
            [PostView(post=post, viewer_key=key) for n in range(data['views'])
             if (key := f'seed-{n}') not in seeded])

    def comment(self, post, author, body, written, parent=None):
        comment = Comment.objects.filter(post=post, author=author, body=body).first()
        if comment is None:
            comment = Comment.objects.create(post=post, author=author, body=body, parent=parent)
            Comment.objects.filter(pk=comment.pk).update(created_at=written)
        return comment
