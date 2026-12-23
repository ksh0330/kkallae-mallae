import re

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.http import content_disposition_header
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404
from analysis.models import AnalysisRun

from .markdown import build_report


def report_filename(run):
    """kkallae-프로젝트이름-날짜.md. 날짜는 분석한 날이다. 파일 이름에 쓸 수 없는 글자는 -로 바꾼다."""
    name = re.sub(r'[\\/:*?"<>|\s\x00-\x1f\x7f]+', '-', run.project.name).strip('-.') or 'project'
    return f'kkallae-{name}-{timezone.localtime(run.completed_at or run.created_at):%Y-%m-%d}.md'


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
            'Content-Disposition': content_disposition_header(True, report_filename(run)),
        })
