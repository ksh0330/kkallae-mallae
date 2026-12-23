"""오류 화면과 오류 보고서에서 비밀 값을 가리는 규칙."""

from django.views.debug import SafeExceptionReporterFilter


class AlwaysHideSecrets(SafeExceptionReporterFilter):
    """Django는 DEBUG=True이면 sensitive_variables와 sensitive_post_parameters를 무시한다.

    사용자가 가져온 AI 키는 개발 중에도 화면에 나오면 안 되므로 항상 가린다.
    """

    def is_active(self, request):
        return True
