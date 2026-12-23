from django.conf import settings
from django.db import models
from django.db.models import Q


class AIExplanation(models.Model):
    """AI 호출 한 번의 기록. 성공한 설명은 같은 근거에 재사용하고, 행의 수로 호출 횟수를 제한한다.

    판정은 저장하지 않으며 이 행이 판정을 바꾸지 않는다.
    """

    class Status(models.TextChoices):
        PENDING = 'pending', '요청 중'
        SUCCEEDED = 'succeeded', '성공'
        FAILED = 'failed', '실패'

    # 계정이나 프로젝트를 지워도 전체 호출 횟수가 줄지 않게 한다.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='ai_explanations',
    )
    evidence_key = models.CharField(max_length=64, help_text='프롬프트 버전, 모델, 근거의 SHA-256')
    prompt_version = models.CharField(max_length=20)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    error_code = models.CharField(max_length=50, blank=True)
    own_key = models.BooleanField(default=False, help_text='사용자의 키로 부른 호출. 하루 한도에 넣지 않는다.')
    content = models.JSONField(default=dict, blank=True, help_text='summary, points, next_steps')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [
            # 같은 근거를 동시에 두 번 요청하지 않는다. 실패하면 다시 요청할 수 있다.
            models.UniqueConstraint(
                fields=['evidence_key'], condition=Q(status__in=['pending', 'succeeded']),
                name='uq_ai_explanation_active',
            ),
        ]

    def __str__(self):
        return f'{self.evidence_key[:12]} ({self.status})'
