# 김승현 담당 — 커뮤니티 게시글/댓글/좋아요
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404
from packaging.utils import canonicalize_name
from rest_framework import status
from rest_framework.generics import DestroyAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOwner, IsOwnerOrReadOnly
from community.models import Comment, Post, PostLike
from community.serializers import CommentSerializer, PostDetailSerializer, PostListSerializer


def posts_for(user):
    return Post.objects.select_related('author', 'package').annotate(
        comment_count=Count('comments', distinct=True),
        like_count=Count('likes', distinct=True),
        is_liked=Exists(PostLike.objects.filter(post=OuterRef('pk'), user_id=user.pk)),
    ).order_by('-created_at', '-id')  # 집계하면 Meta.ordering이 적용되지 않는다


def detail_data(user, post_id):
    post = posts_for(user).prefetch_related('comments__author').get(pk=post_id)
    return PostDetailSerializer(post).data


class PostPagination(PageNumberPagination):
    page_size = 20


class PostListView(ListCreateAPIView):
    """목록은 로그인 없이 볼 수 있다. ?package=로 패키지 이름을 지정한다."""

    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = PostPagination
    serializer_class = PostListSerializer

    def get_queryset(self):
        posts = posts_for(self.request.user)
        name = self.request.query_params.get('package', '').strip()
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


class CommentCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        post = get_object_or_404(Post, pk=post_id)
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(post=post, author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CommentDetailView(DestroyAPIView):
    permission_classes = [IsAuthenticated, IsOwner]
    lookup_url_kwarg = 'comment_id'

    def get_queryset(self):
        return Comment.objects.filter(post_id=self.kwargs['post_id'])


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
