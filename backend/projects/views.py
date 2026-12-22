from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsProjectOwner, get_project_or_404
from config.exceptions import AppAPIException
from projects.models import Project, ProjectMember
from projects.serializers import (
    DependencyFileSerializer,
    DependencyFileUploadSerializer,
    ProjectDetailSerializer,
    ProjectMemberCreateSerializer,
    ProjectMemberSerializer,
    ProjectSerializer,
)
from projects.services import add_dependency_file, create_project


class ProjectListView(APIView):
    def get(self, request):
        projects = Project.objects.filter(members__user=request.user).select_related('owner')
        return Response(ProjectSerializer(projects, many=True, context={'request': request}).data)

    def post(self, request):
        serializer = ProjectSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        project = create_project(request.user, **serializer.validated_data)
        return Response(
            ProjectDetailSerializer(project, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class OwnerWriteProjectView(APIView):
    """조회는 팀원까지, 변경은 소유자만 허용한다. 외부인은 404, 팀원의 변경은 403."""

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated()]
        return [IsAuthenticated(), IsProjectOwner()]

    def get_project(self):
        project = get_project_or_404(self.request.user, self.kwargs['project_id'])
        self.check_object_permissions(self.request, project)
        return project


class ProjectDetailView(OwnerWriteProjectView):
    def get(self, request, project_id):
        return self._respond(self.get_project())

    def patch(self, request, project_id):
        serializer = ProjectSerializer(
            self.get_project(), data=request.data, partial=True, context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        return self._respond(serializer.save())

    def delete(self, request, project_id):
        self.get_project().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _respond(self, project):
        return Response(ProjectDetailSerializer(project, context={'request': self.request}).data)


class ProjectMemberView(OwnerWriteProjectView):
    def get(self, request, project_id):
        members = self.get_project().members.select_related('user')
        return Response(ProjectMemberSerializer(members, many=True).data)

    def post(self, request, project_id):
        project = self.get_project()
        serializer = ProjectMemberCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                member = ProjectMember.objects.create(
                    project=project, user=serializer.validated_data['username'],
                )
        except IntegrityError as exc:
            raise AppAPIException(
                '이미 프로젝트에 속한 사용자입니다.',
                code='ALREADY_MEMBER',
                status_code=status.HTTP_409_CONFLICT,
            ) from exc
        return Response(ProjectMemberSerializer(member).data, status=status.HTTP_201_CREATED)


class DependencyFileUploadView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        serializer = DependencyFileUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dependency_file = add_dependency_file(project, serializer.validated_data['file'])
        return Response(
            DependencyFileSerializer(dependency_file).data, status=status.HTTP_201_CREATED,
        )
