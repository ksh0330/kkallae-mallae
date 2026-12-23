from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsProjectOwner, get_project_or_404
from analysis.environment import analysis_state
from analysis.file_warnings import MISSING, build_warnings, check_file
from analysis.requirements_parser import RequirementsFileError, parse_requirements
from config.exceptions import AppAPIException
from projects.files import current_file_set, current_files
from projects.models import DependencyFile, Project
from projects.package_requests import cancel_request, create_request, decide_request, reevaluate_request
from projects.requirements_text import build_agents, build_constraints, build_requirements
from projects.serializers import (
    DependencyFileHistorySerializer,
    DependencyFileSerializer,
    DependencyFileUploadSerializer,
    MemberSearchSerializer,
    MemberUserSerializer,
    PackageRequestCreateSerializer,
    PackageRequestDecisionSerializer,
    PackageRequestSerializer,
    ProjectDetailSerializer,
    ProjectInfoSerializer,
    ProjectMemberCreateSerializer,
    ProjectMemberSerializer,
    ProjectSerializer,
)
from projects.services import (
    add_member, create_project, find_member_candidates, remove_dependency_file, restore_dependency_file,
    upload_dependency_file,
)
from projects.starters import starters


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


class ProjectInfoView(APIView):
    """pyproject.toml의 이름, 설명, Python 버전. 프로젝트를 만들기 전에 입력란을 채우는 데 쓴다."""

    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = ProjectInfoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data['file'])


class ProjectStarterView(APIView):
    """용도별 패키지 목록. AI 사용 횟수를 쓰지 않는다."""

    def get(self, request):
        return Response(starters())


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
        member = add_member(project, serializer.validated_data['username'])
        return Response(ProjectMemberSerializer(member).data, status=status.HTTP_201_CREATED)


class MemberCandidateView(OwnerWriteProjectView):
    """팀원으로 추가할 사용자를 찾는다. 추가할 수 있는 소유자만 쓰고, 이메일은 응답에 넣지 않는다."""

    def get_permissions(self):
        return [IsAuthenticated(), IsProjectOwner()]

    def get(self, request, project_id):
        project = self.get_project()
        serializer = MemberSearchSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        candidates = find_member_candidates(project, serializer.validated_data['q'])
        return Response(MemberUserSerializer(candidates, many=True).data)


class DependencyFileUploadView(APIView):
    """지난 의존성 파일 목록(최신순)과 업로드"""

    parser_classes = [MultiPartParser]

    def get(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        files = project.dependency_files.prefetch_related('analysis_runs')
        current = [file.pk for file in current_files(project)]
        context = {'latest_id': current[0] if current else None, 'current_ids': current}
        return Response(DependencyFileHistorySerializer(files, many=True, context=context).data)

    def post(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        serializer = DependencyFileUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dependency_file = upload_dependency_file(
            project, source=serializer.validated_data['source'], **serializer.validated_data['file'])
        return Response(
            DependencyFileSerializer(dependency_file, context={'files': current_file_set(project)}).data,
            status=status.HTTP_201_CREATED,
        )


class DependencyFileDetailView(APIView):
    def get(self, request, project_id, file_id):
        project = get_project_or_404(request.user, project_id)
        return Response(DependencyFileSerializer(get_object_or_404(project.dependency_files, pk=file_id)).data)

    def delete(self, request, project_id, file_id):
        """함께 분석하는 파일에서 뺀다. 기록은 남는다. 업로드처럼 팀원 모두 할 수 있다."""
        project = get_project_or_404(request.user, project_id)
        remove_dependency_file(project, get_object_or_404(project.dependency_files, pk=file_id))
        return Response(status=status.HTTP_204_NO_CONTENT)


class DependencyFileRestoreView(APIView):
    """고른 지난 파일을 새 버전으로 저장한다. 업로드처럼 팀원 모두 할 수 있다."""

    def post(self, request, project_id, file_id):
        project = get_project_or_404(request.user, project_id)
        dependency_file = get_object_or_404(project.dependency_files, pk=file_id)
        restored = restore_dependency_file(project, dependency_file)
        return Response(
            DependencyFileSerializer(restored, context={'files': current_file_set(project)}).data,
            status=status.HTTP_201_CREATED,
        )


class PackageRequestView(APIView):
    """추가 요청의 조회와 처리는 팀원 모두 할 수 있다."""

    def respond(self, project, data, status_code=status.HTTP_200_OK, **kwargs):
        context = {
            'request': self.request, 'member_count': project.members.count(),
            'project': project, 'latest_file': current_file_set(project),
        }
        return Response(
            PackageRequestSerializer(data, context=context, **kwargs).data, status=status_code,
        )


class PackageRequestListView(PackageRequestView):
    def get(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        package_requests = project.package_requests.select_related('requester', 'decided_by')
        return self.respond(project, package_requests, many=True)

    def post(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        serializer = PackageRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        package_request = create_request(project, request.user, **serializer.validated_data)
        return self.respond(project, package_request, status.HTTP_201_CREATED)


class PackageRequestDetailView(PackageRequestView):
    def patch(self, request, project_id, request_id):
        project = get_project_or_404(request.user, project_id)
        package_request = get_object_or_404(project.package_requests, pk=request_id)
        serializer = PackageRequestDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decide_request(
            package_request, request.user,
            status=serializer.validated_data['status'],
            note=serializer.validated_data['decision_note'],
        )
        return self.respond(project, package_request)


class PackageRequestReevaluateView(PackageRequestView):
    """대기 중인 요청을 지금 파일과 팀 환경으로 다시 판정한다."""

    def post(self, request, project_id, request_id):
        project = get_project_or_404(request.user, project_id)
        package_request = get_object_or_404(project.package_requests, pk=request_id)
        return self.respond(project, reevaluate_request(package_request))


class PackageRequestCancelView(PackageRequestView):
    """대기 중인 요청을 요청한 사람이나 프로젝트 소유자가 취소한다."""

    def post(self, request, project_id, request_id):
        project = get_project_or_404(request.user, project_id)
        package_request = get_object_or_404(project.package_requests, pk=request_id)
        return self.respond(project, cancel_request(package_request, request.user))


def file_edits(project, file):
    """requirements로 바꿔 읽은 파일에서, 마지막으로 올린 내용과 달라진 패키지 줄. 원본은 사람이 고친다."""
    uploaded = project.dependency_files.filter(name=file.name, source=DependencyFile.Source.UPLOAD).first()
    if uploaded is None or uploaded.pk == file.pk:
        return []
    try:
        before, after = ({line.normalized_name: line.raw_line.strip() for line in parse_requirements(content)
                          if line.normalized_name} for content in (uploaded.raw_content, file.raw_content))
    except RequirementsFileError:
        return []
    return [
        {'file': file.display_name, 'before': before.get(name, ''), 'after': text}
        for name, text in after.items() if before.get(name) != text]


class BaselineView(APIView):
    """지금 의존성 파일을 requirements.txt, constraints.txt, AGENTS.md 문구로 내보낸다."""

    def get(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        export_type = request.query_params.get('type')
        if export_type not in ('requirements', 'constraints', 'agents'):
            raise ValidationError({'type': ['requirements, constraints, agents 중 하나를 지정하세요.']})
        latest = current_file_set(project)
        if latest is None:
            raise AppAPIException(
                '아직 승인된 패키지가 없습니다. 패키지를 요청해 승인받으면 requirements.txt가 만들어집니다.'
                if project.kind == Project.Kind.NEW else '아직 등록한 의존성 파일이 없습니다.',
                code='NO_DEPENDENCY_FILE',
                status_code=status.HTTP_404_NOT_FOUND,
            )
        try:
            lines = latest.parse()
        except RequirementsFileError as exc:
            raise AppAPIException(
                str(exc), code='DEPENDENCY_FILE_INVALID', status_code=status.HTTP_409_CONFLICT) from exc
        is_analysed, results = check_file(latest)
        if export_type == 'requirements':
            filename, content = 'requirements.txt', build_requirements(latest)
        elif export_type == 'constraints':
            filename, content = 'constraints.txt', build_constraints(lines)
        else:
            filename = 'AGENTS.md'
            content = build_agents(
                lines, project.python_version, project.platforms,
                {number: result.security_status for number, result in results.items()} if is_analysed else None,
                still_affected={n for n, result in results.items() if result.security_status == 'affected'},
                missing={n for n, result in results.items() if result.error_code in MISSING})
        converted = [file for file in latest.files if file.format]
        return Response({
            'type': export_type,
            'converted': [file.display_name for file in converted],
            'file_count': len(latest.files),
            'edits': [edit for file in converted for edit in file_edits(project, file)],
            'filename': filename,
            'content': content,
            'dependency_file_id': latest.pk,
            'is_analysed': is_analysed,
            'warnings': build_warnings(
                latest, is_analysed, results,
                is_environment_changed=analysis_state(project, latest)['status'] == 'environment_changed'),
        })
