# 김승현 담당 — 커뮤니티 게시글/댓글/좋아요
from django.conf import settings
from django.db import transaction
from django.db.models import Count, Exists, F, IntegerField, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.crypto import salted_hmac
from packaging.utils import canonicalize_name
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated, ValidationError
from rest_framework.generics import DestroyAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.mixins import UpdateModelMixin
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOwner, IsOwnerOrReadOnly
from community.models import Comment, Post, PostLike, PostView
from community.serializers import CommentCreateSerializer, CommentSerializer, PostDetailSerializer, PostListSerializer
from config.search import filter_by_words, split_words
from vulnerabilities.models import Vulnerability, VulnerabilityAlias


def posts_for(user):
    # 댓글, 좋아요와 함께 조인하면 행이 곱해지므로 따로 센다.
    views = PostView.objects.filter(post=OuterRef('pk')).order_by().values('post').annotate(n=Count('pk')).values('n')
    return Post.objects.select_related('author', 'package').annotate(
        comment_count=Count('comments', distinct=True, filter=Q(comments__deleted_at=None)),
        like_count=Count('likes', distinct=True),
        view_count=Coalesce(Subquery(views, output_field=IntegerField()), 0),
        is_liked=Exists(PostLike.objects.filter(post=OuterRef('pk'), user_id=user.pk)),
    ).order_by('-created_at', '-id')  # 집계하면 Meta.ordering이 적용되지 않는다


# ?sort= 값. relevance는 검색어가 없으면 latest와 같다. 순위가 같으면 최신 글이 먼저이다.
SORTS = {
    'relevance': ['-relevance'],
    'latest': [],
    'likes': ['-like_count'],
    'comments': ['-comment_count'],
    'views': ['-view_count'],
}


def _labels(choices, word):
    return [value for value, label in choices if word in label.lower()]


def _any_platform(values):
    condition = Q(pk__in=[])
    for value in values:
        condition |= Q(platform__contains=value)
    return condition


def _conditions(word):
    name = canonicalize_name(word).strip('-') or word  # 기호뿐이면 적은 그대로 찾는다
    aliases = VulnerabilityAlias.objects.filter(vulnerability=OuterRef('vulnerability_id'), alias__icontains=word)
    return [
        (Q(title__icontains=word), 3),
        (Q(package__name__icontains=word) | Q(package__normalized_name__contains=name)
         | Q(vulnerability__osv_id__icontains=word) | Exists(aliases), 2),
        (Q(body__icontains=word) | Q(outcome__in=_labels(Post.Outcome.choices, word))
         | _any_platform(_labels(Post.Platform.choices, word)), 1),
    ]


def list_posts(posts, text, sort):
    """모든 단어가 제목, 패키지, 취약점 ID(CVE 등 별칭 포함), 내용, 결과, 운영체제 중 어딘가에 있는 글을 정렬한다."""
    if sort not in SORTS:
        raise ValidationError({'sort': [f'{", ".join(SORTS)} 중에서 고르세요.']})
    words = split_words(text)
    if words:
        posts = filter_by_words(posts, words, _conditions)
    elif sort == 'relevance':
        sort = 'latest'
    return posts.order_by(*SORTS[sort], '-created_at', '-id')


def viewer_key(request):
    """같은 사람을 알아보는 값. 회원은 계정, 비회원은 IP와 브라우저로 구분한다."""
    if request.user.is_authenticated:
        viewer = f'user:{request.user.pk}'
    else:
        address = request.META.get('REMOTE_ADDR', '')
        # 호스팅의 프록시 뒤에서는 REMOTE_ADDR이 프록시 주소이다. 프록시가 없으면 누구나 꾸밀 수 있는 헤더라 쓰지 않는다.
        if settings.SECURE_PROXY_SSL_HEADER:
            address = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip() or address
        viewer = f'guest:{address}:{request.META.get("HTTP_USER_AGENT", "")}'
    return salted_hmac('community.PostView', viewer, algorithm='sha256').hexdigest()


def detail_data(user, post_id):
    post = posts_for(user).prefetch_related('comments__author').get(pk=post_id)
    return PostDetailSerializer(post).data


class PostPagination(PageNumberPagination):
    page_size = 20


class PostListView(ListCreateAPIView):
    """목록은 로그인 없이 볼 수 있다. ?q=는 키워드 검색, ?package=는 패키지 이름, ?sort=는 SORTS의 값이다.

    ?outcome=은 말머리(none은 일반),
    ?author=me는 내가 쓴 글만 보여 주며 로그인이 필요하다.
    """

    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = PostPagination
    serializer_class = PostListSerializer

    def get_queryset(self):
        params = self.request.query_params
        posts = list_posts(posts_for(self.request.user), params.get('q', ''), params.get('sort') or 'relevance')
        author = params.get('author', '')
        if author:
            if author != 'me':
                raise ValidationError({'author': ['me만 쓸 수 있습니다.']})
            if not self.request.user.is_authenticated:
                raise NotAuthenticated
            posts = posts.filter(author=self.request.user)
        outcome = params.get('outcome', '')
        if outcome:
            # none은 말머리를 고르지 않은 글(일반)이다.
            if outcome != 'none' and outcome not in Post.Outcome.values:
                raise ValidationError({'outcome': [f'none, {", ".join(Post.Outcome.values)} 중에서 고르세요.']})
            posts = posts.filter(outcome='' if outcome == 'none' else outcome)
        name = params.get('package', '').strip()
        return posts.filter(package__normalized_name=canonicalize_name(name)) if name else posts

    def create(self, request, *args, **kwargs):
        serializer = PostDetailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.save(author=request.user)
        return Response(detail_data(request.user, post.pk), status=status.HTTP_201_CREATED)


class PostDetailView(RetrieveUpdateDestroyAPIView):
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    serializer_class = PostDetailSerializer
    lookup_url_kwarg = 'post_id'

    def get_queryset(self):
        return posts_for(self.request.user).prefetch_related('comments__author')

    def retrieve(self, request, *args, **kwargs):
        post = self.get_object()
        # 열 때마다(새로고침 포함) 1씩 센다. 고치려고 불러올 때(?peek=1)는 세지 않는다.
        if request.method == 'GET' and not request.query_params.get('peek'):
            PostView.objects.create(post=post, viewer_key=viewer_key(request))
            post.view_count += 1
        return Response(self.get_serializer(post).data)


class VulnerabilitySearchView(APIView):
    """글에 붙일 취약점을 ID를 몰라도 찾는다. ?package=의 취약점이나 ?q=가 ID, 별칭, 요약에 있는 것."""

    permission_classes = [IsAuthenticated]
    LIMIT = 20

    def get(self, request):
        name = request.query_params.get('package', '').strip()
        words = split_words(request.query_params.get('q', '')[:100])
        if not name and not words:
            raise ValidationError({'q': ['패키지 이름이나 찾을 단어를 입력하세요.']})
        found = Vulnerability.objects.filter(withdrawn_at=None)
        if name:
            found = found.filter(packages__normalized_name=canonicalize_name(name))
        for word in words:
            aliases = VulnerabilityAlias.objects.filter(vulnerability=OuterRef('pk'), alias__icontains=word)
            found = found.filter(Q(osv_id__icontains=word) | Q(summary__icontains=word) | Exists(aliases))
        found = found.order_by(F('published_at').desc(nulls_last=True), 'osv_id').prefetch_related('aliases')
        # 같은 취약점이 GHSA와 PYSEC에 따로 있으면 요약이 있는 GHSA 하나만 보여 준다.
        unique = {}
        for item in found:
            aliases = sorted(alias.alias for alias in item.aliases.all())
            key = next((alias for alias in aliases if alias.startswith('CVE-')), item.pk)
            if key not in unique or item.pk.startswith('GHSA-'):
                unique[key] = {'id': item.pk, 'summary': item.summary, 'aliases': aliases}
        return Response(list(unique.values())[:self.LIMIT])


class CommentCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        post = get_object_or_404(Post, pk=post_id)
        serializer = CommentCreateSerializer(data=request.data, context={'post': post})
        with transaction.atomic():
            serializer.is_valid(raise_exception=True)
            serializer.save(post=post, author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CommentDetailView(UpdateModelMixin, DestroyAPIView):
    """댓글 수정과 삭제. 답글이 있는 댓글을 지우면 내용만 비우고 자리를 남긴다."""

    permission_classes = [IsAuthenticated, IsOwner]
    serializer_class = CommentSerializer
    lookup_url_kwarg = 'comment_id'

    def get_queryset(self):
        return Comment.objects.filter(post_id=self.kwargs['post_id'], deleted_at=None)

    def patch(self, request, *args, **kwargs):
        return self.partial_update(request, *args, **kwargs)

    def perform_update(self, serializer):
        comment = serializer.instance
        body = serializer.validated_data.get('body', comment.body)
        if body != comment.body:
            serializer.save(edited_at=timezone.now())

    @transaction.atomic
    def perform_destroy(self, comment):
        # 답글을 다는 요청, 다른 답글을 지우는 요청과 순서를 정한다. 맨 위 댓글을 먼저 잠근다.
        root = Comment.objects.select_for_update().filter(pk=comment.parent_id or comment.pk).first()
        if comment.parent_id is None and comment.replies.exists():
            Comment.objects.filter(pk=comment.pk).update(body='', deleted_at=timezone.now())
            return
        comment.delete()
        # 자리만 남은 댓글은 마지막 답글이 지워지면 함께 없앤다.
        if root and root.deleted_at and not root.replies.exists():
            root.delete()


class PostLikeView(APIView):
    """같은 요청을 반복해도 결과가 같다."""

    permission_classes = [IsAuthenticated]

    def put(self, request, post_id):
        post = get_object_or_404(Post, pk=post_id)
        PostLike.objects.get_or_create(post=post, user=request.user)
        return self.respond(post, True)

    def delete(self, request, post_id):
        post = get_object_or_404(Post, pk=post_id)
        PostLike.objects.filter(post=post, user=request.user).delete()
        return self.respond(post, False)

    def respond(self, post, is_liked):
        return Response({'is_liked': is_liked, 'like_count': post.likes.count()})
