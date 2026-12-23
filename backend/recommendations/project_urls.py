# 하연주 담당 — /api/projects/<project_id>/recommendations/... 엔드포인트
from django.urls import path

from .views import PinRecommendationView

urlpatterns = [
    path('pins/', PinRecommendationView.as_view(), name='project-pin-recommendations'),
]
