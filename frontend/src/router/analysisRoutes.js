import PackageListView from '@/views/packages/PackageListView.vue'
import AnalysisDetailView from '@/views/analysis/AnalysisDetailView.vue'

// 하연주 담당 영역 라우트 (패키지 탐색, 분석 결과, 추천, AI 설명)
export default [
  {
    path: '/packages',
    name: 'package-list',
    component: PackageListView,
  },
  {
    path: '/analyses/:analysisId',
    name: 'analysis-detail',
    component: AnalysisDetailView,
    props: true,
  },
]
