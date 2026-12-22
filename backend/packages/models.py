from django.db import models


class Package(models.Model):
    """PyPI 패키지와 최신 버전 메타데이터."""

    class LicenseStatus(models.TextChoices):
        EXPRESSION = 'expression', 'SPDX 표현식'
        FREE_TEXT = 'free_text', '자유 형식 텍스트'
        CLASSIFIER_ONLY = 'classifier_only', '분류자만 있음'
        UNKNOWN = 'unknown', '미확인'

    class OsvStatus(models.TextChoices):
        FOUND = 'vulnerabilities_found', '취약점 발견'
        NONE_KNOWN = 'no_known_vulnerabilities', '알려진 취약점 미발견'
        FAILED = 'query_failed', '조회 실패'
        NOT_QUERIED = 'not_queried', '미조회'

    name = models.CharField(max_length=200)
    normalized_name = models.CharField(max_length=200, unique=True, help_text='PEP 503 정규화 이름')
    summary = models.TextField(blank=True)
    latest_version = models.CharField(max_length=100, blank=True)
    latest_released_at = models.DateTimeField(null=True, blank=True)
    requires_python = models.CharField(max_length=255, blank=True)
    license_expression = models.CharField(max_length=255, blank=True)
    license_text = models.TextField(blank=True)
    license_status = models.CharField(
        max_length=20, choices=LicenseStatus.choices, default=LicenseStatus.UNKNOWN,
    )
    keywords = models.TextField(blank=True)
    classifiers = models.JSONField(default=list, blank=True)
    project_urls = models.JSONField(default=dict, blank=True)
    repository_url = models.URLField(max_length=500, blank=True)
    download_rank = models.PositiveIntegerField(null=True, blank=True, db_index=True)
    # 월간 다운로드가 32비트 정수 범위를 넘는 패키지가 있다(boto3).
    download_count = models.BigIntegerField(null=True, blank=True)
    osv_status = models.CharField(
        max_length=30, choices=OsvStatus.choices, default=OsvStatus.NOT_QUERIED,
        help_text='미발견은 안전 보증이 아니다.',
    )
    osv_checked_at = models.DateTimeField(null=True, blank=True)
    source_url = models.URLField(max_length=500)
    collected_at = models.DateTimeField()

    def __str__(self):
        return self.name


class PackageVersion(models.Model):
    """PyPI에 등록된 릴리스."""

    class YankedStatus(models.TextChoices):
        NONE = 'none', '없음'
        PARTIAL = 'partial', '일부 파일'
        ALL = 'all', '전체 파일'
        NO_FILES = 'no_files', '배포 파일 없음'

    class DependencyStatus(models.TextChoices):
        COLLECTED = 'collected', '수집됨'
        NOT_PROVIDED = 'not_provided', 'PyPI 미제공'
        NOT_COLLECTED = 'not_collected', '미수집'
        FAILED = 'query_failed', '조회 실패'

    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='versions')
    version = models.CharField(max_length=100, help_text='PyPI 원문')
    normalized_version = models.CharField(
        max_length=100, blank=True,
        help_text='동등 버전 조회용. 표기만 다른 릴리스가 실제로 있어 UNIQUE가 아니다.',
    )
    is_prerelease = models.BooleanField(null=True, blank=True)
    released_at = models.DateTimeField(null=True, blank=True)
    requires_python = models.CharField(max_length=255, blank=True)
    yanked_status = models.CharField(max_length=10, choices=YankedStatus.choices)
    yanked_reason = models.TextField(blank=True)
    dependency_status = models.CharField(
        max_length=20, choices=DependencyStatus.choices, default=DependencyStatus.NOT_COLLECTED,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['package', 'version'], name='uq_package_version'),
        ]
        indexes = [
            models.Index(fields=['package', 'normalized_version'], name='ix_package_normalized'),
        ]

    def __str__(self):
        return f'{self.package_id}:{self.version}'


class PackageDependency(models.Model):
    """버전이 선언한 의존성(requires_dist) 한 건. 설치 결과가 아니라 선언이다."""

    package_version = models.ForeignKey(
        PackageVersion, on_delete=models.CASCADE, related_name='dependencies',
    )
    requirement = models.CharField(max_length=1000, help_text='원문')
    # 카탈로그에 없는 패키지가 많아 FK로 두지 않는다. 해석할 수 없으면 빈 값.
    name = models.CharField(max_length=200, blank=True, db_index=True, help_text='정규화 이름')
    specifier = models.CharField(max_length=500, blank=True)
    marker = models.CharField(max_length=500, blank=True)
    is_extra = models.BooleanField(
        null=True, blank=True, help_text='extra 조건 여부. Python/OS 조건은 marker로 구분한다.',
    )

    class Meta:
        verbose_name_plural = 'package dependencies'
        constraints = [
            models.UniqueConstraint(
                fields=['package_version', 'requirement'], name='uq_version_requirement',
            ),
        ]

    def __str__(self):
        return self.requirement
