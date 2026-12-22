import hashlib

from django.conf import settings
from django.db import models

from projects.validators import validate_platforms, validate_python_version


class Project(models.Model):
    """팀이 함께 쓰는 프로젝트. 생성은 projects.services.create_project()를 사용한다."""

    # 계정 삭제로 팀의 프로젝트와 이력이 함께 지워지지 않게 한다.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='owned_projects',
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    python_version = models.CharField(
        max_length=20, validators=[validate_python_version], help_text='예: 3.11.9',
    )
    platforms = models.JSONField(
        validators=[validate_platforms], help_text='예: ["windows", "macos"]',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return self.name


class ProjectMember(models.Model):
    """프로젝트에 접근할 수 있는 사용자. 소유자도 role=owner로 등록한다."""

    class Role(models.TextChoices):
        OWNER = 'owner', '소유자'
        MEMBER = 'member', '팀원'

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='project_memberships',
    )
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['project', 'user'], name='uq_project_member'),
        ]

    def __str__(self):
        return f'{self.project_id}:{self.user_id} ({self.role})'


class DependencyFile(models.Model):
    """requirements 원문. 수정하지 않고 바뀔 때마다 새 행으로 추가한다."""

    class Source(models.TextChoices):
        UPLOAD = 'upload', '업로드'
        REQUEST = 'request', '추가 요청 승인'

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='dependency_files')
    raw_content = models.TextField()
    content_sha256 = models.CharField(
        max_length=64, editable=False,
        help_text='raw_content(UTF-8)의 해시. 같은 내용을 다시 올릴 수 있어 UNIQUE가 아니다.',
    )
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.UPLOAD)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.project_id}:{self.content_sha256[:12]}'

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError('DependencyFile은 수정할 수 없습니다. 새로 추가하세요.')
        self.content_sha256 = hashlib.sha256(self.raw_content.encode('utf-8')).hexdigest()
        super().save(*args, **kwargs)
