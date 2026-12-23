from os.path import basename

from django.contrib.auth import get_user_model
from rest_framework import serializers

from analysis.environment import analysis_state
from projects.files import current_file_set
from projects.importers import UnreadableFile, convert, max_bytes
from projects.importers.pyproject import read_project_info
from projects.models import DependencyFile, PackageRequest, Project, ProjectMember
from projects.package_requests import can_approve, can_cancel, is_current
from projects.requirements_text import InvalidRequestText, count_packages, find_existing, parse_request_text, unread_lines
from projects.services import mask_url_credentials
from projects.validators import MAX_FILE_BYTES, find_content_problem

User = get_user_model()
MAX_NAME = DependencyFile._meta.get_field('name').max_length


class MemberUserSerializer(serializers.ModelSerializer):
    """다른 사용자에게 보이는 정보. 이메일은 넣지 않는다."""

    class Meta:
        model = User
        fields = ['id', 'username']
        read_only_fields = fields


class DependencyFileSerializer(serializers.ModelSerializer):
    """context의 files(함께 쓰는 FileSet)를 주면 그 안의 파일을 가리키는 -r을 읽지 못한 항목에서 뺀다."""

    name = serializers.CharField(source='display_name', help_text='파일 이름')
    requirements_txt = serializers.CharField(source='raw_content', help_text='저장한 requirements.txt 내용')
    unread_lines = serializers.SerializerMethodField(help_text='requirements.txt에서 패키지로 읽지 못한 줄')

    class Meta:
        model = DependencyFile
        fields = [
            'id', 'source', 'content_sha256', 'created_at', 'format', 'python_version', 'unread', 'requirements_txt',
            'unread_lines', 'name',
        ]
        read_only_fields = fields

    def get_unread_lines(self, dependency_file):
        return unread_lines(dependency_file.raw_content)

    def to_representation(self, dependency_file):
        data = super().to_representation(dependency_file)
        if files := self.context.get('files'):
            for key in ('unread', 'unread_lines'):
                data[key] = files.without_included(data[key])
        return data


class DependencyFileHistorySerializer(serializers.ModelSerializer):
    """지난 파일 목록의 한 줄. 원문은 상세에서만 보낸다."""

    name = serializers.CharField(source='display_name')
    is_latest = serializers.SerializerMethodField()
    is_current = serializers.SerializerMethodField(help_text='지금 함께 분석하는 파일인지. 이름마다 최신 하나이다')
    package_count = serializers.SerializerMethodField(help_text='패키지로 읽을 수 있는 줄 수')
    latest_analysis = serializers.SerializerMethodField(help_text='이 파일을 마지막으로 분석한 결과. 없으면 null')

    class Meta:
        model = DependencyFile
        fields = [
            'id', 'source', 'format', 'content_sha256', 'created_at', 'is_latest', 'package_count', 'latest_analysis',
            'name', 'is_current',
        ]
        read_only_fields = fields

    def get_is_latest(self, dependency_file):
        return dependency_file.pk == self.context['latest_id']

    def get_is_current(self, dependency_file):
        return dependency_file.pk in self.context['current_ids']

    def get_package_count(self, dependency_file):
        return count_packages(dependency_file.raw_content)

    def get_latest_analysis(self, dependency_file):
        run = next(iter(dependency_file.analysis_runs.all()), None)
        return {'id': run.pk, 'status': run.status, 'completed_at': run.completed_at} if run else None


class ProjectSerializer(serializers.ModelSerializer):
    owner = MemberUserSerializer(read_only=True)
    role = serializers.SerializerMethodField(help_text='요청한 사용자의 역할')

    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'python_version', 'platforms', 'owner', 'role', 'created_at', 'kind', 'icon',
        ]
        read_only_fields = ['id', 'created_at']

    def get_role(self, project):
        is_owner = project.owner_id == self.context['request'].user.pk
        return ProjectMember.Role.OWNER if is_owner else ProjectMember.Role.MEMBER


class ProjectDetailSerializer(ProjectSerializer):
    latest_dependency_file = serializers.SerializerMethodField()
    dependency_files = serializers.SerializerMethodField(help_text='지금 함께 분석하는 파일. 첫 항목은 latest_dependency_file과 같다')
    analysis_state = serializers.SerializerMethodField(help_text='지금 파일과 환경을 분석했는지')

    class Meta(ProjectSerializer.Meta):
        fields = [*ProjectSerializer.Meta.fields, 'latest_dependency_file', 'analysis_state', 'dependency_files']

    def get_latest_dependency_file(self, project):
        latest = current_file_set(project)
        return DependencyFileSerializer(latest.primary, context={'files': latest}).data if latest else None

    def get_dependency_files(self, project):
        latest = current_file_set(project)
        return DependencyFileSerializer(latest.files, many=True, context={'files': latest}).data if latest else []

    def get_analysis_state(self, project):
        return analysis_state(project, current_file_set(project))


class ProjectMemberSerializer(serializers.ModelSerializer):
    user = MemberUserSerializer(read_only=True)

    class Meta:
        model = ProjectMember
        fields = ['user', 'role']
        read_only_fields = fields


class UsernameField(serializers.SlugRelatedField):
    def to_internal_value(self, data):
        if isinstance(data, str) and '\x00' in data:
            self.fail('does_not_exist')  # PostgreSQL은 NUL 문자로 조회할 수 없다
        return super().to_internal_value(data)


class ProjectMemberCreateSerializer(serializers.Serializer):
    username = UsernameField(
        slug_field='username',
        queryset=User.objects.filter(is_active=True),
        error_messages={'does_not_exist': '사용자를 찾을 수 없습니다.'},
    )


class MemberSearchSerializer(serializers.Serializer):
    q = serializers.CharField(min_length=2, max_length=254)


class ProjectInfoSerializer(serializers.Serializer):
    """pyproject.toml에서 프로젝트를 만들 때 채울 값을 읽는다. 저장하지 않는다."""

    file = serializers.FileField()

    def validate_file(self, file):
        if basename(file.name or '').strip().lower() != 'pyproject.toml':
            raise serializers.ValidationError('pyproject.toml 파일을 올려 주세요.', code='unsupported_format')
        if file.size > MAX_FILE_BYTES:
            raise serializers.ValidationError('파일은 100KB 이하여야 합니다.', code='file_too_large')
        try:
            return read_project_info(file.read().decode('utf-8-sig'))
        except UnicodeDecodeError as exc:
            raise serializers.ValidationError('UTF-8 텍스트 파일만 올릴 수 있습니다.', code='invalid_encoding') from exc
        except UnreadableFile as exc:
            raise serializers.ValidationError(str(exc), code=exc.code) from exc


class DependencyFileUploadSerializer(serializers.Serializer):
    """업로드 파일을 저장할 값 {name, content, format, unread, python_version}로 바꾼다. requirements 문법은 분석 단계에서 해석한다."""

    file = serializers.FileField()
    source = serializers.ChoiceField(
        choices=[DependencyFile.Source.UPLOAD, DependencyFile.Source.VERSION], default=DependencyFile.Source.UPLOAD,
        help_text='분석 결과의 버전을 적용해 만든 파일이면 version')

    def validate_file(self, file):
        limit = max_bytes(file.name)
        if file.size > limit:
            size = '100KB' if limit == MAX_FILE_BYTES else '2MB'
            raise serializers.ValidationError(f'파일은 {size} 이하여야 합니다.', code='file_too_large')
        try:
            content = file.read().decode('utf-8-sig')
        except UnicodeDecodeError as exc:
            raise serializers.ValidationError(
                'UTF-8 텍스트 파일만 올릴 수 있습니다.', code='invalid_encoding',
            ) from exc
        # 인증 정보를 가리면 길어질 수 있으므로 저장할 내용으로 검사한다.
        content = mask_url_credentials(content)
        values = {'content': content, 'name': basename(file.name or '').strip()[-MAX_NAME:]}
        if content.strip() and '\x00' not in content:
            try:
                converted = convert(file.name, content)
            except UnreadableFile as exc:
                raise serializers.ValidationError(str(exc), code=exc.code) from exc
            if converted:
                values = {
                    **values, 'content': converted.requirements_txt, 'format': converted.label, 'unread': converted.unread,
                    'python_version': converted.python_version}
        # 줄 수는 바꾼 뒤의 내용으로 센다. 원래 파일의 크기는 위에서 확인했다.
        problem = find_content_problem(values['content'])
        if problem:
            raise serializers.ValidationError(*problem)
        if not count_packages(values['content']):
            shown = [f'{row["line_number"]}번째 줄: {row["reason"]}' for row in unread_lines(values['content'])[:3]]
            raise serializers.ValidationError(
                ' '.join(['파일에서 읽을 수 있는 패키지가 없어 저장하지 않았습니다.', *shown]), code='no_requirements')
        return values


class PackageRequestSerializer(serializers.ModelSerializer):
    requester = MemberUserSerializer(read_only=True)
    decided_by = MemberUserSerializer(read_only=True)
    can_approve = serializers.SerializerMethodField(help_text='요청한 사용자가 지금 승인할 수 있는지')
    can_cancel = serializers.SerializerMethodField(help_text='요청한 사용자가 지금 취소할 수 있는지')
    already_in_file = serializers.SerializerMethodField(help_text='지금 파일에 이미 있는 같은 패키지. 없으면 null')
    is_outdated = serializers.SerializerMethodField(help_text='판정한 뒤에 파일이나 팀 환경이 변경되었는지')

    class Meta:
        model = PackageRequest
        fields = [
            'id', 'requester', 'raw_text', 'requirement', 'purpose', 'verdict', 'verdict_detail',
            'status', 'can_approve', 'decided_by', 'decision_note', 'created_at', 'decided_at',
            'already_in_file', 'is_outdated', 'can_cancel',
        ]
        read_only_fields = fields

    # 처리한 요청은 그때의 기록이므로 지금 파일과 비교하지 않는다.
    def get_already_in_file(self, package_request):
        latest = self.context['latest_file']
        if package_request.status != PackageRequest.Status.PENDING or latest is None:
            return None
        for file in latest.files:
            existing = find_existing(file.raw_content, package_request.requirement)
            if existing:
                return {**existing, 'file': file.display_name}
        return None

    def get_is_outdated(self, package_request):
        return package_request.status == PackageRequest.Status.PENDING and not is_current(
            package_request, self.context['project'], self.context['latest_file'])

    def get_can_approve(self, package_request):
        return package_request.status == PackageRequest.Status.PENDING and can_approve(
            package_request, self.context['request'].user, self.context['member_count'],
        )

    def get_can_cancel(self, package_request):
        return package_request.status == PackageRequest.Status.PENDING and can_cancel(
            package_request, self.context['request'].user, self.context['project'])


class PackageRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PackageRequest
        fields = ['raw_text', 'purpose']

    def validate(self, attrs):
        try:
            attrs['requirement'] = parse_request_text(attrs['raw_text'])
        except InvalidRequestText as exc:
            raise serializers.ValidationError({'raw_text': [str(exc)]}) from exc
        return attrs


class PackageRequestDecisionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[PackageRequest.Status.APPROVED, PackageRequest.Status.REJECTED],
    )
    decision_note = serializers.CharField(max_length=1000, allow_blank=True, default='')

    def validate(self, attrs):
        if attrs['status'] == PackageRequest.Status.REJECTED and not attrs['decision_note']:
            raise serializers.ValidationError({'decision_note': ['거절 사유를 입력하세요.']})
        return attrs
