import DashboardView from '@/views/DashboardView.vue'
import LoginView from '@/views/auth/LoginView.vue'
import RegisterView from '@/views/auth/RegisterView.vue'
import ProjectListView from '@/views/projects/ProjectListView.vue'
import ProjectDetailView from '@/views/projects/ProjectDetailView.vue'
import CommunityListView from '@/views/community/CommunityListView.vue'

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
    component: LoginView,
  },
  {
    path: '/register',
    name: 'register',
    component: RegisterView,
  },
  {
    path: '/projects',
    name: 'project-list',
    component: ProjectListView,
  },
  {
    path: '/projects/:projectId',
    name: 'project-detail',
    component: ProjectDetailView,
    props: true,
  },
  {
    path: '/community',
    name: 'community-list',
    component: CommunityListView,
  },
]
