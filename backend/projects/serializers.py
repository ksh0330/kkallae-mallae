from django.contrib.auth import get_user_model
from rest_framework import serializers

from projects.models import DependencyFile, Project, ProjectMember

User = get_user_model()

MAX_FILE_BYTES = 100 * 1024
MAX_FILE_LINES = 100


class MemberUserSerializer(serializers.ModelSerializer):
    """다른 사용자에게 보이는 정보. 이메일은 넣지 않는다."""

    class Meta:
        model = User
        fields = ['id', 'username']
        read_only_fields = fields


class DependencyFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = DependencyFile
        fields = ['id', 'source', 'content_sha256', 'created_at']
        read_only_fields = fields


class ProjectSerializer(serializers.ModelSerializer):
    owner = MemberUserSerializer(read_only=True)
    role = serializers.SerializerMethodField(help_text='요청한 사용자의 역할')

    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'python_version', 'platforms', 'owner', 'role', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_role(self, project):
        is_owner = project.owner_id == self.context['request'].user.pk
        return ProjectMember.Role.OWNER if is_owner else ProjectMember.Role.MEMBER


class ProjectDetailSerializer(ProjectSerializer):
    latest_dependency_file = serializers.SerializerMethodField()

    class Meta(ProjectSerializer.Meta):
        fields = [*ProjectSerializer.Meta.fields, 'latest_dependency_file']

    def get_latest_dependency_file(self, project):
        latest = project.dependency_files.first()
        return DependencyFileSerializer(latest).data if latest else None


class ProjectMemberSerializer(serializers.ModelSerializer):
    user = MemberUserSerializer(read_only=True)

    class Meta:
        model = ProjectMember
        fields = ['user', 'role']
        read_only_fields = fields


class ProjectMemberCreateSerializer(serializers.Serializer):
    username = serializers.SlugRelatedField(
        slug_field='username',
        queryset=User.objects.filter(is_active=True),
        error_messages={'does_not_exist': '사용자를 찾을 수 없습니다.'},
    )


class DependencyFileUploadSerializer(serializers.Serializer):
    """업로드 파일을 텍스트로 바꾼다. requirements 문법은 분석 단계에서 해석한다."""

    file = serializers.FileField()

    def validate_file(self, file):
        if file.size > MAX_FILE_BYTES:
            raise serializers.ValidationError('파일은 100KB 이하여야 합니다.', code='file_too_large')
        try:
            content = file.read().decode('utf-8-sig')
        except UnicodeDecodeError as exc:
            raise serializers.ValidationError(
                'UTF-8 텍스트 파일만 올릴 수 있습니다.', code='invalid_encoding',
            ) from exc
        if '\x00' in content:
            raise serializers.ValidationError('텍스트 파일만 올릴 수 있습니다.', code='invalid_text')
        if not content.strip():
            raise serializers.ValidationError('파일 내용이 비어 있습니다.', code='empty')
        if len(content.splitlines()) > MAX_FILE_LINES:
            raise serializers.ValidationError('파일은 100줄 이하여야 합니다.', code='too_many_lines')
        return content
