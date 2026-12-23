# 하연주 담당 — /api/projects/<project_id>/analyses/... 엔드포인트
from django.urls import path

from .views import ProjectAnalysisListView

urlpatterns = [
    path('', ProjectAnalysisListView.as_view(), name='project-analysis-list'),
]
