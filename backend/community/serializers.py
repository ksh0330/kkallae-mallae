from django.core.validators import RegexValidator
from packaging.utils import canonicalize_name
from rest_framework import serializers

from community.models import Comment, Post
from config.banned_words import check_banned_words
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
    """OSV ID나 CVE 번호로 받고 OSV ID로 돌려준다. 빈 문자열은 null과 같다."""

    def get_attribute(self, post):
        return post.vulnerability_id  # 글마다 취약점을 조회하지 않는다

    def to_representation(self, osv_id):
        return osv_id

    def run_validation(self, data=serializers.empty):
        return super().run_validation(None if data == '' else data)

    def to_internal_value(self, data):
        vulnerability = None
        if isinstance(data, str):
            vulnerability = Vulnerability.objects.filter(pk=data.strip()).first() or self.find_by_cve(data.strip().upper())
        if vulnerability is None:
            raise serializers.ValidationError('등록되지 않은 취약점 ID입니다. GHSA나 CVE로 시작하는 번호를 확인하세요.')
        return vulnerability

    def find_by_cve(self, cve):
        """CVE 하나에 여러 레코드가 있으면 철회되지 않은 것, GHSA, ID 순으로 하나를 고른다."""
        if not cve.startswith('CVE-'):
            return None
        matches = Vulnerability.objects.filter(aliases__alias=cve)
        return min(
            matches, default=None,
            key=lambda found: (found.withdrawn_at is not None, not found.pk.startswith('GHSA-'), found.pk),
        )


class PlatformsField(serializers.Field):
    """운영체제 여러 개를 목록으로 주고받는다. 저장은 쉼표로 이은 문자열이다."""

    def to_representation(self, value):
        return value.split(',') if value else []

    def to_internal_value(self, data):
        if not isinstance(data, list) or any(item not in Post.Platform.values for item in data):
            raise serializers.ValidationError(f'{", ".join(Post.Platform.values)} 중에서 고른 목록이어야 합니다.')
        return ','.join(value for value in Post.Platform.values if value in data)


class CommentSerializer(serializers.ModelSerializer):
    """댓글 수정에는 이 serializer를 쓴다. 답글의 위치(parent)는 처음 쓸 때만 정한다."""

    author = MemberUserSerializer(read_only=True)
    body = serializers.CharField(max_length=2000, validators=[check_banned_words])
    is_edited = serializers.SerializerMethodField()
    is_deleted = serializers.SerializerMethodField(help_text='답글 때문에 자리만 남은 댓글')

    class Meta:
        model = Comment
        fields = ['id', 'author', 'body', 'created_at', 'parent', 'is_edited', 'is_deleted']
        read_only_fields = ['parent']

    def get_is_edited(self, comment):
        return comment.edited_at is not None and comment.deleted_at is None

    def get_is_deleted(self, comment):
        return comment.deleted_at is not None

    def to_representation(self, comment):
        data = super().to_representation(comment)
        if comment.deleted_at is not None:
            data.update(author={'id': None, 'username': ''}, body='삭제된 댓글입니다')
        return data


class CommentCreateSerializer(CommentSerializer):
    """context의 post에 있는 댓글에만 답글을 달 수 있다."""

    parent = serializers.PrimaryKeyRelatedField(
        queryset=Comment.objects.none(), required=False, allow_null=True,
        error_messages={'does_not_exist': '대댓글을 달 댓글이 없습니다.'},
    )

    class Meta(CommentSerializer.Meta):
        read_only_fields = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 댓글을 지우는 요청과 겹치지 않게 잠근다.
        self.fields['parent'].queryset = Comment.objects.select_for_update().filter(post=self.context['post'])

    def validate_parent(self, parent):
        if parent is not None and parent.deleted_at is not None:
            raise serializers.ValidationError('삭제된 댓글에는 대댓글을 달 수 없습니다.')
        if parent is not None and parent.parent_id is not None:
            raise serializers.ValidationError('대댓글에는 다시 대댓글을 달 수 없습니다.')
        return parent


class PostListSerializer(serializers.ModelSerializer):
    author = MemberUserSerializer(read_only=True)
    package = PackageField(required=False, allow_null=True)
    vulnerability = VulnerabilityField(required=False, allow_null=True)
    platforms = PlatformsField(source='platform', required=False)
    comment_count = serializers.IntegerField(read_only=True)
    like_count = serializers.IntegerField(read_only=True)
    view_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = [
            'id', 'author', 'title', 'package', 'vulnerability', 'package_version', 'python_version',
            'platforms', 'outcome', 'comment_count', 'like_count', 'view_count', 'created_at',
            'updated_at',
        ]


class PostDetailSerializer(PostListSerializer):
    title = serializers.CharField(max_length=200, validators=[check_banned_words])
    body = serializers.CharField(max_length=10000, validators=[check_banned_words])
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
