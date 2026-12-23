# 김승현 담당 — 커뮤니티 게시글/댓글/좋아요
from django.conf import settings
from django.db import models


class FixtureManager(models.Manager):
    """fixture를 pk 없이 적재해 기존 글을 덮어쓰지 않고, 다시 적재해도 중복되지 않게 한다."""

    def __init__(self, lookup=()):
        super().__init__()
        self.lookup = lookup

    def get_by_natural_key(self, *values):
        # 같은 값의 글이 여러 개여도 적재가 실패하지 않도록 첫 행을 쓴다.
        return self.filter(**dict(zip(self.lookup, values))).order_by('pk')[:1].get()


class Post(models.Model):
    """설치·대응 경험 글. 환경과 결과는 작성자가 적은 값이며 검증하지 않는다."""

    class Platform(models.TextChoices):
        WINDOWS = 'windows', 'Windows'
        MACOS = 'macos', 'macOS'
        LINUX = 'linux', 'Linux'

    class Outcome(models.TextChoices):
        INSTALLED = 'installed', '설치 성공'
        FAILED = 'failed', '설치 실패'
        WORKAROUND = 'workaround', '우회 방법'
        CONFLICT = 'conflict', '버전 충돌'
        SECURITY = 'security', '취약점'
        QUESTION = 'question', '질문'
        INFO = 'info', '정보'

    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='posts')
    # 카탈로그를 다시 적재하다 지워져도 글은 남긴다.
    package = models.ForeignKey(
        'packages.Package', on_delete=models.SET_NULL, null=True, blank=True, related_name='posts',
    )
    vulnerability = models.ForeignKey(
        'vulnerabilities.Vulnerability', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='posts',
    )
    title = models.CharField(max_length=200)
    body = models.TextField(max_length=10000)
    package_version = models.CharField(max_length=100, blank=True)
    python_version = models.CharField(max_length=20, blank=True)
    # 여러 개면 'windows,linux'처럼 쉼표로 잇는다.
    platform = models.CharField(max_length=30, blank=True)
    outcome = models.CharField(max_length=10, choices=Outcome.choices, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = FixtureManager(['author__username', 'title'])

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return self.title

    def natural_key(self):
        return self.author.username, self.title


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='comments')
    # 답글은 한 단계만 단다. 계정과 함께 댓글이 지워져도 다른 사람의 답글은 남긴다.
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies')
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    edited_at = models.DateTimeField(null=True, blank=True, help_text='내용을 마지막으로 고친 시각')
    deleted_at = models.DateTimeField(
        null=True, blank=True, help_text='답글이 있어 자리만 남긴 댓글을 지운 시각. 내용은 비운다')

    objects = FixtureManager(['author__username', 'post__author__username', 'post__title', 'body'])

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f'{self.post_id}:{self.pk}'

    def natural_key(self):
        return self.author.username, *self.post.natural_key(), self.body


class PostLike(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='post_likes')

    objects = FixtureManager(['user__username', 'post__author__username', 'post__title'])

    class Meta:
        constraints = [models.UniqueConstraint(fields=['post', 'user'], name='uq_post_like')]

    def __str__(self):
        return f'{self.post_id}:{self.user_id}'

    def natural_key(self):
        return self.user.username, *self.post.natural_key()


class PostView(models.Model):
    """글을 본 사람. 한 사람은 한 번만 남는다. 사용자 ID나 IP 대신 비밀 키로 만든 해시만 저장한다."""

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='views')
    viewer_key = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['post', 'viewer_key'], name='uq_post_view')]

    def __str__(self):
        return f'{self.post_id}:{self.viewer_key[:8]}'
