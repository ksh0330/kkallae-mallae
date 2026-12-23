from django.shortcuts import get_object_or_404
from packaging.utils import canonicalize_name
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .catalog import attach_latest_counts, describe, packages_with_counts, search
from .popularity import suggest_package
from .serializers import PackageDetailSerializer, PackageListSerializer


class PackagePagination(PageNumberPagination):
    page_size = 20


class PackageListView(ListAPIView):
    """PyPI 패키지 목록과 검색. 로그인 없이 볼 수 있고, 만료된 토큰이 있어도 막지 않는다."""

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = PackageListSerializer
    pagination_class = PackagePagination

    def get_queryset(self):
        return search(self.request.query_params.get('q', ''))

    def paginate_queryset(self, queryset):
        return attach_latest_counts(super().paginate_queryset(queryset))  # 보여줄 20개만 판정한다

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        # 찾은 것이 있으면 비슷한 이름을 찾느라 시간을 쓰지 않는다.
        response.data['suggestion'] = (
            None if response.data['count'] else suggest_package(request.query_params.get('q', '')))
        return response


class PackageDetailView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, name):
        package = get_object_or_404(packages_with_counts(), normalized_name=canonicalize_name(name))
        return Response({**PackageDetailSerializer(package).data, **describe(package)})
