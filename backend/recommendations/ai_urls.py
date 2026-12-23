# 김승현 담당 — /api/ai/... 엔드포인트. 구현은 explanations 앱에 있다.
from django.urls import path

from explanations.views import (
    ExplanationStatusView,
    ExplanationView,
    KeyCheckView,
    PackageIdeaView,
    PersonalIdeaView,
    ProjectIdeaView,
    UsageView,
)

urlpatterns = [
    path('explanations/', ExplanationView.as_view(), name='ai-explanations'),
    path('status/', ExplanationStatusView.as_view(), name='ai-status'),
    path('key-check/', KeyCheckView.as_view(), name='ai-key-check'),
    path('usage/', UsageView.as_view(), name='ai-usage'),
    path('project-ideas/', ProjectIdeaView.as_view(), name='ai-project-ideas'),
    path('personal-ideas/', PersonalIdeaView.as_view(), name='ai-personal-ideas'),
    path('package-ideas/', PackageIdeaView.as_view(), name='ai-package-ideas'),
]
