# 하연주 담당 — requirements 분석, 스냅샷, 재검증
from django.urls import path

from .views import AnalysisApplyView, AnalysisDetailView

urlpatterns = [
    path('<int:analysis_id>/', AnalysisDetailView.as_view(), name='analysis-detail'),
    path('<int:analysis_id>/apply/', AnalysisApplyView.as_view(), name='analysis-apply'),
]
