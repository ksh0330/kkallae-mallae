from django.db import models
from django.db.models import Q


class AnalysisRun(models.Model):
    """분석 한 번의 스냅샷. 생성은 analysis.services.run_analysis()를 사용한다."""

    class Status(models.TextChoices):
        PENDING = 'pending', '대기'
        COMPLETED = 'completed', '완료'  # 취약점이 없다는 뜻이 아니다
        PARTIAL = 'partial', '일부 미확인'
        FAILED = 'failed', '실패'

    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='analysis_runs')
    dependency_file = models.ForeignKey(
        'projects.DependencyFile', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='analysis_runs',
    )
    previous_run = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='next_runs',
        help_text='재분석 비교 기준. 같은 프로젝트의 분석이어야 한다.',
    )
    snapshot_content = models.TextField(blank=True, help_text='여러 파일이면 files의 순서대로 이어 붙인 내용')
    files = models.JSONField(
        default=list, blank=True, help_text='함께 분석한 파일 [{dependency_file, name, format, first_line}]')
    conflicts = models.JSONField(default=list, blank=True, help_text='버전이 다르거나 함께 설치할 수 없는 패키지')
    environment = models.JSONField(default=dict, blank=True, help_text='분석 당시 Python 버전과 플랫폼')
    plans = models.JSONField(default=list, blank=True, help_text='두 가지 안. docs/team-plan.md 5절')
    unpinned = models.JSONField(
        default=list, blank=True, help_text='버전을 고정하지 않은 줄을 계산한 설치 버전으로 확인한 결과')
    transitive = models.JSONField(
        null=True, blank=True, help_text='파일에 없지만 같이 설치되는 패키지의 확인 결과. null이면 저장하기 전의 분석')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    judgement_version = models.CharField(max_length=20, blank=True)
    error_code = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.project_id}:{self.pk} ({self.status})'

    @property
    def file_ids(self):
        """함께 분석한 파일. 파일 목록을 기록하기 전의 분석은 dependency_file 하나이다."""
        return [file['dependency_file'] for file in self.files] or [self.dependency_file_id]


class AnalysisItem(models.Model):
    """requirements 한 줄의 분석 결과. 주석과 빈 줄은 행을 만들지 않는다."""

    class InputStatus(models.TextChoices):
        VALID = 'valid', '버전 고정'
        VERSION_NOT_PINNED = 'version_not_pinned', '버전 미고정'
        UNSUPPORTED = 'unsupported', '지원하지 않는 형식'
        PARSE_ERROR = 'parse_error', '해석 실패'

    class QueryStatus(models.TextChoices):
        NOT_QUERIED = 'not_queried', '미조회'
        SUCCESS = 'success', '조회 성공'
        PARTIAL = 'partial', '일부 조회 실패'
        FAILED = 'failed', '조회 실패'

    class SecurityStatus(models.TextChoices):
        NOT_EVALUATED = 'not_evaluated', '미평가'
        AFFECTED = 'affected', '취약점 발견'
        UNKNOWN = 'unknown', '미확인'
        NO_KNOWN = 'no_known_vulnerabilities', '알려진 취약점 미발견'

    analysis_run = models.ForeignKey(AnalysisRun, on_delete=models.CASCADE, related_name='items')
    line_number = models.PositiveIntegerField(help_text='snapshot_content의 줄 번호')
    raw_line = models.TextField(help_text='URL의 인증 정보는 가린 뒤 저장한다.')
    package_name = models.CharField(max_length=200, blank=True)
    normalized_name = models.CharField(max_length=200, blank=True)
    package = models.ForeignKey(
        'packages.Package', on_delete=models.SET_NULL, null=True, blank=True, related_name='analysis_items',
    )
    specifier = models.CharField(max_length=500, blank=True)
    environment_marker = models.CharField(max_length=500, blank=True)
    pinned_version = models.CharField(max_length=100, blank=True, help_text='==로 고정된 버전만 저장한다.')
    input_status = models.CharField(max_length=20, choices=InputStatus.choices)
    query_status = models.CharField(
        max_length=20, choices=QueryStatus.choices, default=QueryStatus.NOT_QUERIED,
    )
    security_status = models.CharField(
        max_length=30, choices=SecurityStatus.choices, default=SecurityStatus.NOT_EVALUATED,
    )
    error_code = models.CharField(max_length=50, blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    stored_checked_at = models.DateTimeField(
        null=True, blank=True, help_text='OSV에 연결하지 못해 저장된 자료로 판정했으면 그 자료를 확인한 시각')

    class Meta:
        ordering = ['line_number']
        constraints = [
            models.UniqueConstraint(fields=['analysis_run', 'line_number'], name='uq_analysis_item_line'),
            # 조회하지 않았거나 실패한 결과를 '취약점 없음'으로 저장하지 못하게 한다.
            models.CheckConstraint(name='ck_analysis_item_state', condition=(
                Q(
                    input_status__in=['valid', 'version_not_pinned', 'unsupported', 'parse_error'],
                    query_status='not_queried', security_status='not_evaluated',
                )
                | Q(input_status='valid', query_status__in=['success', 'partial'],
                    security_status__in=['affected', 'unknown'])
                | Q(input_status='valid', query_status='failed', security_status='unknown')
                | Q(input_status='valid', query_status='success',
                    security_status='no_known_vulnerabilities', error_code='')
            )),
        ]

    def __str__(self):
        return f'{self.analysis_run_id}:{self.line_number} {self.normalized_name}'


class Finding(models.Model):
    """분석 항목에서 찾은 취약점. evidence는 분석 당시 근거이며 저장 후 수정하지 않는다."""

    class Judgement(models.TextChoices):
        AFFECTED = 'affected', '영향 있음'
        UNKNOWN = 'unknown', '판정 불가'

    class ResponseStatus(models.TextChoices):
        OPEN = 'open', '미대응'
        IN_PROGRESS = 'in_progress', '대응 중'
        ACTION_TAKEN = 'action_taken', '조치함'
        IGNORED = 'ignored', '무시'

    analysis_item = models.ForeignKey(AnalysisItem, on_delete=models.CASCADE, related_name='findings')
    vulnerability = models.ForeignKey(
        'vulnerabilities.Vulnerability', on_delete=models.PROTECT, related_name='findings',
    )
    judgement = models.CharField(max_length=10, choices=Judgement.choices)
    severity = models.CharField(max_length=10, blank=True, help_text='분석 당시 값. 빈 값은 미확인')
    evidence = models.JSONField(default=dict)
    response_status = models.CharField(
        max_length=20, choices=ResponseStatus.choices, default=ResponseStatus.OPEN,
    )
    response_updated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['analysis_item', 'vulnerability'], name='uq_finding'),
        ]

    def __str__(self):
        return f'{self.analysis_item_id}:{self.vulnerability_id}'
