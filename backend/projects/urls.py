from django.urls import include, path

urlpatterns = [
    # 하연주 담당 프로젝트 하위 분석/추천 엔드포인트 연결
    path('<int:project_id>/analyses/', include('analysis.project_urls')),
    path('<int:project_id>/recommendations/', include('recommendations.project_urls')),
]
