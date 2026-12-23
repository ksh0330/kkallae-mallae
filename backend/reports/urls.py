# 분석 결과 보고서 — config/urls.py에서 /api/analyses/ 아래에 연결한다.
from django.urls import path

from .views import AnalysisReportView

urlpatterns = [
    path('<int:analysis_id>/report/', AnalysisReportView.as_view(), name='analysis-report'),
]
