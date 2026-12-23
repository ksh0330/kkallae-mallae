import AccountView from '@/views/account/AccountView.vue'
import AiUsageView from '@/views/AiUsageView.vue'
import HomeView from '@/views/home/HomeView.vue'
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
    name: 'home',
    component: HomeView,
  },
  {
    path: '/login',
    name: 'login',
    meta: { title: '로그인', guestOnly: true },
    component: LoginView,
  },
  {
    path: '/register',
    name: 'register',
    meta: { title: '회원가입', guestOnly: true },
    component: RegisterView,
  },
  {
    path: '/projects',
    name: 'project-list',
    meta: { title: '내 프로젝트', requiresAuth: true },
    component: ProjectListView,
  },
  {
    path: '/projects/:projectId',
    name: 'project-detail',
    meta: { title: '프로젝트', requiresAuth: true },
    component: ProjectDetailView,
    props: true,
  },
  {
    path: '/account',
    name: 'account',
    meta: { title: '내 정보', requiresAuth: true },
    component: AccountView,
  },
  {
    path: '/ai-usage',
    name: 'ai-usage',
    meta: { title: 'AI 사용 한도', requiresAuth: true },
    component: AiUsageView,
  },
  {
    path: '/community',
    name: 'community-list',
    meta: { title: '커뮤니티' },
    component: CommunityListView,
  },
  {
    path: '/community/new',
    name: 'community-new',
    meta: { title: '글쓰기', requiresAuth: true },
    component: PostEditView,
  },
  {
    path: '/community/:postId(\\d+)',
    name: 'community-post',
    meta: { title: '커뮤니티 글' },
    component: PostDetailView,
    props: true,
  },
  {
    path: '/community/:postId(\\d+)/edit',
    name: 'community-edit',
    meta: { title: '글 수정', requiresAuth: true },
    component: PostEditView,
    props: true,
  },
]
