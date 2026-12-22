# 김승현 담당 — /api/ai/... 엔드포인트. 구현은 explanations 앱에 있다.
from django.urls import path

from explanations.views import ExplanationStatusView, ExplanationView

urlpatterns = [
    path('explanations/', ExplanationView.as_view(), name='ai-explanations'),
    path('status/', ExplanationStatusView.as_view(), name='ai-status'),
]
