import hashlib

from django.conf import settings
from django.db import models

from projects.validators import validate_platforms, validate_python_version


class Project(models.Model):
    """팀이 함께 쓰는 프로젝트. 생성은 projects.services.create_project()를 사용한다."""

    class Kind(models.TextChoices):
        NEW = 'new', '새 프로젝트'
        EXISTING = 'existing', '기존 프로젝트'

    class Icon(models.TextChoices):
        # 그림은 프런트의 components/icons.js에 있고 여기에는 이름만 저장한다.
        FOLDER = 'folder', '폴더'
        CODE = 'code', '코드'
        TERMINAL = 'terminal', '터미널'
        GLOBE = 'globe', '지구본'
        CHART = 'chart', '그래프'
        BOOK = 'book', '책'
        CAP = 'cap', '학사모'
        MONEY = 'money', '돈'
        CART = 'cart', '장바구니'
        CALENDAR = 'calendar', '달력'
        PLANE = 'plane', '비행기'
        IMAGE = 'image', '사진'
        MUSIC = 'music', '음악'
        PALETTE = 'palette', '팔레트'
        BRIEFCASE = 'briefcase', '가방'
        HEART = 'heart', '하트'
        COMMENT = 'comment', '말풍선'
        WRENCH = 'wrench', '도구'
        FLASK = 'flask', '실험'
        PAW = 'paw', '반려동물'

    # 계정 삭제로 팀의 프로젝트와 이력이 함께 지워지지 않게 한다.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='owned_projects',
    )
    name = models.CharField(max_length=100)
    description = models.TextField(max_length=1000, blank=True)
    python_version = models.CharField(
        max_length=20, validators=[validate_python_version], help_text='예: 3.11.9',
    )
    platforms = models.JSONField(
        validators=[validate_platforms], help_text='예: ["windows", "macos"]',
    )
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.EXISTING)
    icon = models.CharField(max_length=20, choices=Icon.choices, default=Icon.FOLDER)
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
    """requirements 내용. 수정하지 않고 바뀔 때마다 새 행으로 추가한다.

    다른 형식의 파일은 requirements 줄로 바꿔 raw_content에 저장한다(projects.importers).
    """

    class Source(models.TextChoices):
        UPLOAD = 'upload', '업로드'
        REQUEST = 'request', '추가 요청 승인'
        RESTORE = 'restore', '지난 파일로 되돌림'
        VERSION = 'version', '버전 변경'

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='dependency_files')
    raw_content = models.TextField()
    content_sha256 = models.CharField(
        max_length=64, editable=False,
        help_text='raw_content(UTF-8)의 해시. 같은 내용을 다시 올릴 수 있어 UNIQUE가 아니다.',
    )
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.UPLOAD)
    format = models.CharField(max_length=30, blank=True, help_text='바꾸기 전 형식. requirements.txt이면 빈 값')
    python_version = models.CharField(
        max_length=20, blank=True, help_text='Dockerfile에 적힌 Python 버전. 분석은 프로젝트의 버전으로 한다')
    unread = models.JSONField(
        default=list, blank=True, help_text='읽지 못한 항목 [{line_number, text, reason, is_package}]')
    name = models.CharField(
        max_length=100, blank=True, help_text='올린 파일 이름. 같은 이름은 최신 것만 쓴다. 이름을 기록하기 전의 파일은 빈 값')
    removed_at = models.DateTimeField(null=True, blank=True, help_text='팀이 이 파일을 쓰지 않기로 한 시각')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.project_id}:{self.content_sha256[:12]}'

    @property
    def display_name(self):
        return self.name or self.format or 'requirements.txt'

    @property
    def has_unread_packages(self):
        """설치되는 패키지 가운데 확인하지 못한 것이 있는지."""
        return any(entry['is_package'] for entry in self.unread)

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError('DependencyFile은 수정할 수 없습니다. 새로 추가하세요.')
        self.content_sha256 = hashlib.sha256(self.raw_content.encode('utf-8')).hexdigest()
        super().save(*args, **kwargs)


class PackageRequest(models.Model):
    """패키지 추가 요청과 판정, 팀의 결정. 상태는 package_requests의 decide_request()와 cancel_request()로만 바꾼다."""

    class Verdict(models.TextChoices):
        BLOCK = 'block', '차단'
        REVIEW = 'review', '확인 필요'
        UNKNOWN = 'unknown', '미확인'
        PASS = 'pass', '통과'

    class Status(models.TextChoices):
        PENDING = 'pending', '대기'
        APPROVED = 'approved', '승인'
        REJECTED = 'rejected', '거절'
        CANCELLED = 'cancelled', '취소'

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='package_requests')
    # 계정이 지워져도 팀의 결정 기록은 남긴다.
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='package_requests',
    )
    raw_text = models.CharField(max_length=500, help_text='입력 원문')
    requirement = models.CharField(max_length=1000, help_text='정규화한 요구사항')
    purpose = models.TextField(max_length=1000)
    verdict = models.CharField(max_length=10, choices=Verdict.choices)
    verdict_detail = models.JSONField(help_text='요청 시점의 판정 JSON(docs/team-plan.md 5절)')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='decided_package_requests',
    )
    decision_note = models.TextField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.project_id}:{self.requirement} ({self.status})'
