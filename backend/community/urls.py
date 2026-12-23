# 김승현 담당 — 커뮤니티 게시글/댓글/좋아요
from django.urls import path

from community.views import (
    CommentCreateView,
    CommentDetailView,
    PostDetailView,
    PostLikeView,
    PostListView,
    VulnerabilitySearchView,
)

urlpatterns = [
    path('vulnerabilities/', VulnerabilitySearchView.as_view(), name='post-vulnerabilities'),
    path('posts/', PostListView.as_view(), name='post-list'),
    path('posts/<int:post_id>/', PostDetailView.as_view(), name='post-detail'),
    path('posts/<int:post_id>/comments/', CommentCreateView.as_view(), name='post-comments'),
    path(
        'posts/<int:post_id>/comments/<int:comment_id>/',
        CommentDetailView.as_view(),
        name='post-comment-detail',
    ),
    path('posts/<int:post_id>/like/', PostLikeView.as_view(), name='post-like'),
]
