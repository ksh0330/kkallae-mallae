"""공통 소유권 및 프로젝트 접근 제어 권한 클래스."""

from rest_framework.permissions import SAFE_METHODS, BasePermission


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
    """Project 본인 또는 project FK를 가진 하위 리소스(DependencyFile, AnalysisRun 등)의 소유자만 허용."""

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if hasattr(obj, 'project') and obj.project is not None:
            return getattr(obj.project, 'owner_id', None) == request.user.id
        return getattr(obj, 'owner_id', None) == request.user.id
