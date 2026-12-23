import { computed, ref, watch } from 'vue'
import { getAnalysis, getProject, listAnalyses, listMembers, listPackageRequests } from '@/api/projects'
import { findNextSteps } from '@/views/projects/nextSteps'

// 목록 API에는 파일, 요청, 분석이 없어 프로젝트마다 따로 조회한다. 요청이 너무 많아지지 않게 최근 것만 본다.
const MAX_PROJECTS = 6

// 프로젝트 목록(ref)을 받아 { [id]: { project, requests, runs } }와 다음에 할 일을 돌려준다.
export function useProjectOverviews(projects) {
  const overviews = ref({})
  let latest = 0

  // 하나를 불러오지 못해도 나머지는 보여준다. 실패한 값은 null이며 0개로 보여주지 않는다.
  const read = (request) => request.then(({ data }) => data).catch(() => null)

  async function load(items) {
    const current = ++latest
    const loaded = await Promise.all(
      items.slice(0, MAX_PROJECTS).map(async ({ id }) => {
        const [project, requests, runs, members] = await Promise.all([
          read(getProject(id)),
          read(listPackageRequests(id)),
          read(listAnalyses(id)),
          read(listMembers(id)),
        ])
        // 버전 충돌은 분석 상세에만 있다.
        const analysis = runs?.[0] ? await read(getAnalysis(runs[0].id)) : null
        return { id, project, requests, runs, members, analysis }
      }),
    )
    if (current === latest) {
      overviews.value = Object.fromEntries(loaded.filter(({ project }) => project).map((item) => [item.id, item]))
    }
  }

  watch(projects, load, { immediate: true })

  const steps = computed(() =>
    projects.value.flatMap(({ id }) => (overviews.value[id] ? findNextSteps(overviews.value[id]) : [])),
  )
  return { overviews, steps }
}
