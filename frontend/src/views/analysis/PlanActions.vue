<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppDialog from '@/components/AppDialog.vue'
import AppIcon from '@/components/AppIcon.vue'
import { saveFile } from '@/composables/saveFile'
import { showToast } from '@/composables/useToast'
import { loadPicked, savePicked, versionRequest } from '@/views/projects/pickedPackages'
import ApplyChanges from './ApplyChanges.vue'
import { planFile } from './applyChanges'
import { STRATEGY } from './labels'

// 버전 변경 안 하나로 할 수 있는 일: 바로 적용, 팀에 승인 요청, 복사
const props = defineProps({
  run: { type: Object, required: true },
  plan: { type: Object, required: true },
  // 추천한 안에서만 주 버튼으로 보여준다.
  main: { type: Boolean, default: false },
})

const router = useRouter()

// 환경마다 버전이 다르면 pip가 맞는 줄만 쓰도록 조건을 붙인다.
const SYS_PLATFORM = { windows: 'win32', macos: 'darwin', linux: 'linux' }
const pinLine = ({ package: name, to, environments }) => {
  const marker = environments
    ?.map((env) => `(sys_platform == "${SYS_PLATFORM[env.platform]}" and python_full_version == "${env.python_version}")`)
    .join(' or ')
  return `${name}==${to}${marker ? ` ; ${marker}` : ''}`
}

// 안의 버전을 추가 요청으로 올린다. 판정과 승인은 프로젝트 화면에서 이어진다.
// 환경마다 버전이 다르거나 같은 패키지가 여러 줄이면 한 줄로 요청할 수 없다.
const requests = computed(() =>
  props.plan.changes.map(({ package: name, from, to, environments }) => ({
    requirement: environments ? null : versionRequest(name, to, props.run.items),
    purpose: `취약점 대응: ${name} ${from} → ${to} (${STRATEGY[props.plan.strategy].title})`,
  })),
)
const canRequest = computed(() => requests.value.every(({ requirement }) => requirement))

const confirm = ref(null)

function askTeam() {
  const { id } = props.run.project
  savePicked(id, [...loadPicked(id), ...requests.value])
  router.push({ name: 'project-detail', params: { projectId: id }, hash: '#requests' })
}

// 맨 앞 숫자가 바뀌는 패키지는 적용 창에서 한 번 더 알린다.
const majors = computed(() => [...new Set(props.plan.changes.filter((change) => change.major).map((change) => change.package))])

// 서버가 이 안으로 고친 파일. 딸려 오는 패키지는 더하지 않는다.
const file = computed(() => props.run.plan_files?.find(({ strategy }) => strategy === props.plan.strategy))

function download() {
  const { requirements_txt: content, skipped } = file.value
  saveFile(content, 'requirements.txt')
  showToast(skipped.length
    ? `내려받았습니다. 한 줄로 고칠 수 없는 패키지는 그대로 두었습니다: ${skipped.join(', ')}`
    : '파일에 적은 패키지의 버전을 고쳐 내려받았습니다.')
}

async function copy() {
  try {
    await navigator.clipboard.writeText(props.plan.changes.map(pinLine).join('\n'))
    showToast('변경된 버전을 복사했습니다.')
  } catch {
    showToast('복사하지 못했습니다.', { failed: true })
  }
}
</script>

<template>
  <div class="plan-actions">
    <ApplyChanges
      :run="run"
      label="이 방법 적용"
      :title="`${STRATEGY[plan.strategy].title} 적용`"
      :warning="majors.length ? `맨 앞 숫자가 변경되어 코드를 고쳐야 할 수 있습니다: ${majors.join(', ')}` : ''"
      :main="main"
      :prepare="() => planFile(run, plan.changes)"
    />
    <button v-if="canRequest" class="btn" type="button" @click="confirm.open()"><AppIcon name="users" />팀에 승인 요청</button>
    <button v-if="file" class="btn btn--icon btn--text" type="button" aria-label="변경된 파일 받기" title="변경된 파일 받기" @click="download">
      <AppIcon name="download" />
    </button>
    <button class="btn btn--icon btn--text" type="button" aria-label="변경된 줄 복사" title="변경된 줄 복사" @click="copy">
      <AppIcon name="copy" />
    </button>
    <AppDialog ref="confirm" title="팀에 승인 요청">
      <p>아래 {{ requests.length }}개를 추가 요청으로 올립니다.</p>
      <ul>
        <li v-for="item in requests" :key="item.requirement"><code>{{ item.requirement }}</code></li>
      </ul>
      <div class="actions actions--end">
        <button class="btn" type="button" @click="confirm.close()">취소</button>
        <button class="btn btn--main" type="button" @click="askTeam">{{ requests.length }}개 요청 올리기</button>
      </div>
    </AppDialog>
  </div>
</template>

<style scoped>
.plan-actions { display: flex; flex-wrap: wrap; gap: 10px; }
</style>
