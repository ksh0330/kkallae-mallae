import DashboardView from '@/views/DashboardView.vue'
import LoginView from '@/views/auth/LoginView.vue'
import RegisterView from '@/views/auth/RegisterView.vue'
import ProjectListView from '@/views/projects/ProjectListView.vue'
import ProjectDetailView from '@/views/projects/ProjectDetailView.vue'
import CommunityListView from '@/views/community/CommunityListView.vue'
import PostDetailView from '@/views/community/PostDetailView.vue'
import PostEditView from '@/views/community/PostEditView.vue'

// 김승현 담당 영역 라우트
export default [
  {
    path: '/',
    name: 'dashboard',
    component: DashboardView,
  },
  {
    path: '/login',
    name: 'login',
    meta: { guestOnly: true },
    component: LoginView,
  },
  {
    path: '/register',
    name: 'register',
    meta: { guestOnly: true },
    component: RegisterView,
  },
  {
    path: '/projects',
    name: 'project-list',
    meta: { requiresAuth: true },
    component: ProjectListView,
  },
  {
    path: '/projects/:projectId',
    name: 'project-detail',
    meta: { requiresAuth: true },
    component: ProjectDetailView,
    props: true,
  },
  {
    path: '/community',
    name: 'community-list',
    component: CommunityListView,
  },
  {
    path: '/community/new',
    name: 'community-new',
    meta: { requiresAuth: true },
    component: PostEditView,
  },
  {
    path: '/community/:postId(\\d+)',
    name: 'community-post',
    component: PostDetailView,
    props: true,
  },
  {
    path: '/community/:postId(\\d+)/edit',
    name: 'community-edit',
    meta: { requiresAuth: true },
    component: PostEditView,
    props: true,
  },
]
