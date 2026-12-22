<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { isTimeout, parseApiError } from '@/api/errors'
import { createPackageRequest } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import { loadPicked, packageKey, savePicked } from '../pickedPackages'

// 프로젝트를 만들 때 고른 패키지를 하나씩 추가 요청으로 올린다. 승인은 요청 목록에서 사람이 한다.
const props = defineProps({
  projectId: { type: String, required: true },
  // 이미 올라간 요청. 새로고침한 뒤 같은 패키지를 두 번 올리지 않는다.
  requests: { type: Array, required: true },
})
const emit = defineEmits(['created', 'timeout'])

const UNSURE = '응답을 받지 못했습니다. 아래 목록에 없으면 다시 시도하세요.'

// state: waiting, sending, failed
const items = ref([])
const finished = ref(0)
let isRunning = false
let isGone = false

const store = () =>
  savePicked(props.projectId, items.value.map(({ requirement, purpose, isSent }) => ({ requirement, purpose, isSent })))

function remove(item) {
  items.value = items.value.filter((other) => other !== item)
  store()
}

async function run() {
  if (isRunning) return
  isRunning = true
  let item
  while (!isGone && (item = items.value.find(({ state }) => state === 'waiting'))) {
    item.state = 'sending'
    item.isSent = true
    store()
    try {
      const { data } = await createPackageRequest(props.projectId, {
        raw_text: item.requirement,
        purpose: item.purpose || '프로젝트를 만들 때 고른 패키지',
      })
      // 화면을 떠났어도 요청은 올라갔으므로 남은 목록에서는 뺀다.
      remove(item)
      finished.value += 1
      if (!isGone) emit('created', data)
    } catch (error) {
      item.state = 'failed'
      const { message, fields, status } = parseApiError(error)
      item.isSent = !status
      item.message = isTimeout(error) ? UNSURE : (fields.raw_text?.join(' ') ?? message)
      store()
    }
  }
  isRunning = false
  // 응답을 받지 못한 요청이 그사이 올라갔는지 목록을 다시 확인한다.
  if (!isGone && items.value.some(({ isSent }) => isSent)) emit('timeout')
}

const isListed = (item) => props.requests.some((request) => packageKey(request.requirement) === packageKey(item.requirement))

watch(() => props.requests, () => {
  const listed = items.value.filter((item) => item.state === 'failed' && item.isSent && isListed(item))
  finished.value += listed.length
  listed.forEach(remove)
})

function retry(item) {
  item.state = 'waiting'
  run()
}

onMounted(() => {
  items.value = loadPicked(props.projectId)
    .filter((item) => !isListed(item))
    .map((item) => ({ ...item, state: item.isSent ? 'failed' : 'waiting', message: item.isSent ? UNSURE : '' }))
  store()
  run()
})
onBeforeUnmount(() => (isGone = true))
</script>

<template>
  <div v-if="items.length || finished" class="panel stack">
    <p role="status">
      <strong v-if="items.some(({ state }) => state !== 'failed')">
        고른 패키지를 판정하는 중입니다. {{ finished }}개 끝남, {{ items.length }}개 남음
      </strong>
      <strong v-else-if="finished">판정이 {{ finished }}개 끝났습니다. 아래에서 결과를 확인하고 승인하세요.</strong>
      <strong v-else>아직 요청하지 못한 패키지가 있습니다.</strong>
    </p>
    <ul v-if="items.length">
      <li v-for="item in items" :key="item.requirement" class="row">
        <span>
          {{ item.requirement }}
          <span class="small muted state-text">
            {{ { waiting: '기다리는 중', sending: 'PyPI와 취약점 목록 확인 중…', failed: item.message }[item.state] }}
          </span>
        </span>
        <span v-if="item.state === 'failed'" class="buttons">
          <button class="btn btn--small" type="button" :aria-label="`${item.requirement} 다시 시도`" @click="retry(item)">
            다시 시도
          </button>
          <button class="btn btn--icon" type="button" :aria-label="`${item.requirement} 빼기`" title="빼기" @click="remove(item)">
            <AppIcon name="close" />
          </button>
        </span>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-block: 8px;
  border-top: 1px solid var(--line);
}

.state-text {
  display: block;
}

.buttons {
  display: flex;
  flex: none;
  gap: 8px;
}
</style>
