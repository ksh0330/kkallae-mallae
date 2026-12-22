from django.db import models


class Vulnerability(models.Model):
    """OSV 원본 레코드. 같은 취약점의 GHSA/PYSEC 레코드를 합치지 않고 각각 저장한다."""

    class RecordType(models.TextChoices):
        VULNERABILITY = 'vulnerability', '취약점'
        MALICIOUS_PACKAGE = 'malicious_package', '악성 패키지'

    class Severity(models.TextChoices):
        """GHSA가 제공한 라벨. 빈 값은 미확인이다."""

        LOW = 'LOW'
        MODERATE = 'MODERATE'
        HIGH = 'HIGH'
        CRITICAL = 'CRITICAL'

    osv_id = models.CharField(max_length=64, primary_key=True)
    record_type = models.CharField(
        max_length=20, choices=RecordType.choices, default=RecordType.VULNERABILITY,
    )
    alias_group_id = models.CharField(
        max_length=64, db_index=True,
        help_text='별칭으로 계산한 표시용 값. 바뀔 수 있으므로 이력 비교나 식별자로 쓰지 않는다.',
    )
    summary = models.TextField(blank=True)
    details = models.TextField(blank=True)
    severity = models.CharField(max_length=10, choices=Severity.choices, blank=True)
    cvss = models.JSONField(default=list, blank=True, help_text='CVSS 벡터 원문')
    cwe_ids = models.JSONField(default=list, blank=True)
    references = models.JSONField(default=list, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    modified_at = models.DateTimeField()
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    source_url = models.URLField(max_length=500)
    collected_at = models.DateTimeField()
    packages = models.ManyToManyField(
        'packages.Package', through='PackageVulnerability', related_name='vulnerabilities',
    )

    class Meta:
        verbose_name_plural = 'vulnerabilities'

    def __str__(self):
        return self.osv_id


class VulnerabilityAlias(models.Model):
    """OSV aliases. CVE 하나가 여러 레코드에 걸치므로 alias 단독으로는 유일하지 않다."""

    vulnerability = models.ForeignKey(Vulnerability, on_delete=models.CASCADE, related_name='aliases')
    alias = models.CharField(max_length=64, db_index=True)

    class Meta:
        verbose_name_plural = 'vulnerability aliases'
        constraints = [
            models.UniqueConstraint(fields=['vulnerability', 'alias'], name='uq_vulnerability_alias'),
        ]

    def __str__(self):
        return f'{self.vulnerability_id} = {self.alias}'


class PackageVulnerability(models.Model):
    """패키지와 OSV 레코드의 연결. affected가 영향 판정의 근거이다."""

    package = models.ForeignKey(
        'packages.Package', on_delete=models.CASCADE, related_name='vulnerability_links',
    )
    vulnerability = models.ForeignKey(
        Vulnerability, on_delete=models.CASCADE, related_name='package_links',
    )
    affected = models.JSONField(help_text='이 패키지에 해당하는 OSV affected 객체 전체(배열)')
    fixed_versions = models.JSONField(default=list, blank=True, help_text='affected에서 뽑은 표시용 값')

    class Meta:
        verbose_name_plural = 'package vulnerabilities'
        constraints = [
            models.UniqueConstraint(fields=['package', 'vulnerability'], name='uq_package_vulnerability'),
        ]

    def __str__(self):
        return f'{self.package_id}:{self.vulnerability_id}'
