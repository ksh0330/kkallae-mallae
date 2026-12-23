from django.core.validators import RegexValidator
from packaging.utils import canonicalize_name
from rest_framework import serializers

from community.models import Comment, Post
from packages.models import Package
from packages.versions import parse_version
from projects.serializers import MemberUserSerializer
from vulnerabilities.models import Vulnerability


class PackageField(serializers.Field):
    """이름으로 받고 {name, normalized_name}으로 돌려준다. 빈 문자열은 null과 같다."""

    def to_representation(self, package):
        return {'name': package.name, 'normalized_name': package.normalized_name}

    def run_validation(self, data=serializers.empty):
        return super().run_validation(None if data == '' else data)

    def to_internal_value(self, data):
        package = None
        if isinstance(data, str):
            package = Package.objects.filter(normalized_name=canonicalize_name(data.strip())).first()
        if package is None:
            raise serializers.ValidationError('목록에 없는 패키지입니다. 패키지 화면에서 이름을 확인하세요.')
        return package


class VulnerabilityField(serializers.Field):
    """OSV ID로 받고 돌려준다. 빈 문자열은 null과 같다."""

    def get_attribute(self, post):
        return post.vulnerability_id  # 글마다 취약점을 조회하지 않는다

    def to_representation(self, osv_id):
        return osv_id

    def run_validation(self, data=serializers.empty):
        return super().run_validation(None if data == '' else data)

    def to_internal_value(self, data):
        vulnerability = None
        if isinstance(data, str):
            vulnerability = Vulnerability.objects.filter(pk=data.strip()).first()
        if vulnerability is None:
            raise serializers.ValidationError('등록되지 않은 취약점 ID입니다. 예: GHSA-로 시작하는 OSV ID')
        return vulnerability


class CommentSerializer(serializers.ModelSerializer):
    author = MemberUserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'author', 'body', 'created_at']


class PostListSerializer(serializers.ModelSerializer):
    author = MemberUserSerializer(read_only=True)
    package = PackageField(required=False, allow_null=True)
    vulnerability = VulnerabilityField(required=False, allow_null=True)
    comment_count = serializers.IntegerField(read_only=True)
    like_count = serializers.IntegerField(read_only=True)
    view_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = [
            'id', 'author', 'title', 'package', 'vulnerability', 'package_version', 'python_version',
            'platform', 'outcome', 'comment_count', 'like_count', 'view_count', 'created_at',
            'updated_at',
        ]


class PostDetailSerializer(PostListSerializer):
    python_version = serializers.CharField(
        required=False, allow_blank=True,
        validators=[RegexValidator(r'\A3\.\d{1,2}(\.\d{1,2})?\Z', '3.11 또는 3.11.9처럼 입력하세요.')],
    )
    is_liked = serializers.BooleanField(read_only=True)
    comments = CommentSerializer(many=True, read_only=True)

    class Meta(PostListSerializer.Meta):
        fields = [*PostListSerializer.Meta.fields, 'body', 'is_liked', 'comments']

    def validate_package_version(self, version):
        if version and parse_version(version) is None:
            raise serializers.ValidationError('버전 형식을 확인하세요. 예: 2.32.0')
        return version

    def validate(self, attrs):
        if 'package' in attrs or 'package_version' in attrs:
            def value(name):
                return attrs.get(name, getattr(self.instance, name, None))
            if value('package_version') and value('package') is None:
                raise serializers.ValidationError({'package': ['버전을 적으려면 패키지도 입력하세요.']})
        return attrs
