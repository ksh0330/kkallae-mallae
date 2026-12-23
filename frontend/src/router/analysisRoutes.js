import PackageListView from '@/views/packages/PackageListView.vue'
import PackageDetailView from '@/views/packages/PackageDetailView.vue'
import AnalysisDetailView from '@/views/analysis/AnalysisDetailView.vue'
import GitignoreView from '@/views/gitignore/GitignoreView.vue'

// 하연주 담당 영역 라우트 (패키지 탐색, 분석 결과, 추천, AI 설명)
export default [
  {
    path: '/gitignore',
    name: 'gitignore',
    meta: { title: '.gitignore 만들기' },
    component: GitignoreView,
  },
  {
    path: '/packages',
    name: 'package-list',
    meta: { title: '패키지 검색' },
    component: PackageListView,
  },
  {
    path: '/packages/:name',
    name: 'package-detail',
    meta: { title: '패키지' },
    component: PackageDetailView,
    props: true,
  },
  {
    path: '/analyses/:analysisId',
    name: 'analysis-detail',
    meta: { title: '분석 결과', requiresAuth: true },
    component: AnalysisDetailView,
    props: true,
  },
]
