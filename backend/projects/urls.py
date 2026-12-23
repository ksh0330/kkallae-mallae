from django.urls import include, path

from projects.views import (
    BaselineView,
    DependencyFileDetailView,
    DependencyFileRestoreView,
    DependencyFileUploadView,
    MemberCandidateView,
    PackageRequestCancelView,
    PackageRequestDetailView,
    PackageRequestListView,
    PackageRequestReevaluateView,
    ProjectDetailView,
    ProjectInfoView,
    ProjectListView,
    ProjectMemberView,
    ProjectStarterView,
)
from recommendations.views import ReplacementView

urlpatterns = [
    path('', ProjectListView.as_view(), name='project-list'),
    path('starters/', ProjectStarterView.as_view(), name='project-starters'),
    path('pyproject-info/', ProjectInfoView.as_view(), name='project-pyproject-info'),
    path('<int:project_id>/', ProjectDetailView.as_view(), name='project-detail'),
    path('<int:project_id>/members/', ProjectMemberView.as_view(), name='project-members'),
    path(
        '<int:project_id>/member-candidates/',
        MemberCandidateView.as_view(),
        name='project-member-candidates',
    ),
    path(
        '<int:project_id>/dependency-files/',
        DependencyFileUploadView.as_view(),
        name='project-dependency-files',
    ),
    path(
        '<int:project_id>/dependency-files/<int:file_id>/',
        DependencyFileDetailView.as_view(),
        name='project-dependency-file-detail',
    ),
    path(
        '<int:project_id>/dependency-files/<int:file_id>/restore/',
        DependencyFileRestoreView.as_view(),
        name='project-dependency-file-restore',
    ),
    path(
        '<int:project_id>/package-requests/',
        PackageRequestListView.as_view(),
        name='project-package-requests',
    ),
    path(
        '<int:project_id>/package-requests/<int:request_id>/',
        PackageRequestDetailView.as_view(),
        name='project-package-request-detail',
    ),
    path(
        '<int:project_id>/package-requests/<int:request_id>/reevaluate/',
        PackageRequestReevaluateView.as_view(),
        name='project-package-request-reevaluate',
    ),
    path(
        '<int:project_id>/package-requests/<int:request_id>/cancel/',
        PackageRequestCancelView.as_view(),
        name='project-package-request-cancel',
    ),
    path(
        '<int:project_id>/package-requests/<int:request_id>/recommendation/',
        ReplacementView.as_view(),
        name='project-package-request-recommendation',
    ),
    path('<int:project_id>/baseline/', BaselineView.as_view(), name='project-baseline'),
    # 하연주 담당 프로젝트 하위 분석/추천 엔드포인트 연결
    path('<int:project_id>/analyses/', include('analysis.project_urls')),
    path('<int:project_id>/recommendations/', include('recommendations.project_urls')),
]
