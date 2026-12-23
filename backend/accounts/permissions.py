"""공통 소유권 및 프로젝트 접근 제어 권한 클래스."""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.permissions import SAFE_METHODS, BasePermission

from projects.models import Project


def get_project_or_404(user, project_id):
    """소유자나 팀원이면 Project를 반환하고, 아니거나 없는 프로젝트면 404를 낸다."""
    projects = Project.objects.filter(
        Q(owner_id=user.pk) | Q(pk__in=Project.objects.filter(members__user_id=user.pk)),
    )
    return get_object_or_404(projects, pk=project_id)


def _resolve_owner_id(obj):
    if hasattr(obj, 'owner_id'):
        return obj.owner_id
    if hasattr(obj, 'author_id'):
        return obj.author_id
    if hasattr(obj, 'user_id'):
        return obj.user_id
    return None


class IsOwner(BasePermission):
    """객체 소유자(owner/author/user)만 접근 허용."""

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        return _resolve_owner_id(obj) == request.user.id


class IsOwnerOrReadOnly(BasePermission):
    """조회는 허용하고 변경 요청은 객체 소유자만 허용."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if not request.user or not request.user.is_authenticated:
            return False
        return _resolve_owner_id(obj) == request.user.id


class IsProjectOwner(BasePermission):
    """Project 본인 또는 project FK를 가진 하위 리소스(DependencyFile, AnalysisRun 등)의 소유자만 허용.

    팀원에게는 403이 된다. 외부인에게 404를 주려면 get_project_or_404()로 먼저 조회한다.
    """

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if hasattr(obj, 'project') and obj.project is not None:
            return getattr(obj.project, 'owner_id', None) == request.user.id
        return getattr(obj, 'owner_id', None) == request.user.id
