from django.contrib import admin
from django.urls import include, path

from config.views import HealthCheckView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', HealthCheckView.as_view(), name='api-health'),
    # 김승현 담당 앱 라우트
    path('api/accounts/', include('accounts.urls')),
    path('api/projects/', include('projects.urls')),
    path('api/community/', include('community.urls')),
    # 하연주 담당 앱 라우트
    path('api/packages/', include('packages.urls')),
    path('api/vulnerabilities/', include('vulnerabilities.urls')),
    path('api/analyses/', include('analysis.urls')),
    path('api/analyses/', include('reports.urls')),
    path('api/gitignore/', include('gitignore.urls')),
    path('api/recommendations/', include('recommendations.urls')),
    path('api/ai/', include('recommendations.ai_urls')),
]
