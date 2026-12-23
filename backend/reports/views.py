from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404
from analysis.models import AnalysisRun

from .markdown import build_report


class AnalysisReportView(APIView):
    """저장된 분석 결과를 Markdown 파일로 내려준다. 다시 분석하거나 외부를 조회하지 않는다."""

    def perform_content_negotiation(self, request, force=False):
        # 오류는 JSON으로만 보내므로 Accept: text/markdown 요청이 406이 되지 않게 한다.
        return super().perform_content_negotiation(request, force=True)

    def get(self, request, analysis_id):
        runs = AnalysisRun.objects.select_related('project').prefetch_related('items__findings')
        run = get_object_or_404(runs, pk=analysis_id)
        get_project_or_404(request.user, run.project_id)
        return HttpResponse(build_report(run), content_type='text/markdown; charset=utf-8', headers={
            'Content-Disposition': f'attachment; filename="depverdict-analysis-{run.pk}.md"',
        })
