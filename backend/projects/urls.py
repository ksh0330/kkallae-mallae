from django.urls import include, path

from projects.views import (
    DependencyFileUploadView,
    ProjectDetailView,
    ProjectListView,
    ProjectMemberView,
)

urlpatterns = [
    path('', ProjectListView.as_view(), name='project-list'),
    path('<int:project_id>/', ProjectDetailView.as_view(), name='project-detail'),
    path('<int:project_id>/members/', ProjectMemberView.as_view(), name='project-members'),
    path(
        '<int:project_id>/dependency-files/',
        DependencyFileUploadView.as_view(),
        name='project-dependency-files',
    ),
    # 하연주 담당 프로젝트 하위 분석/추천 엔드포인트 연결
    path('<int:project_id>/analyses/', include('analysis.project_urls')),
    path('<int:project_id>/recommendations/', include('recommendations.project_urls')),
]
