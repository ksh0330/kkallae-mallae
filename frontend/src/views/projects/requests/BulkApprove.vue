<script setup>
import { computed, ref } from 'vue'
import AppDialog from '@/components/AppDialog.vue'
import AppIcon from '@/components/AppIcon.vue'
import { findVerdict } from './verdicts'

const props = defineProps({
  // 지금 승인할 수 있는 대기 요청
  requests: { type: Array, required: true },
  // 승인 함수. 처리 결과를 { approved, skipped }로 돌려준다.
  approve: { type: Function, required: true },
})

const dialog = ref(null)
// 통과가 아닌 요청은 하나씩 확인해야 함께 승인한다.
const checked = ref([])
const isPending = ref(false)
const passed = computed(() => props.requests.filter(({ verdict }) => verdict === 'pass'))
const others = computed(() => props.requests.filter(({ verdict }) => verdict !== 'pass'))
const picked = computed(() => [...passed.value, ...others.value.filter(({ id }) => checked.value.includes(id))])

function open() {
  checked.value = []
  dialog.value.open()
}

const toggle = (id) => {
  checked.value = checked.value.includes(id) ? checked.value.filter((other) => other !== id) : [...checked.value, id]
}

async function send() {
  isPending.value = true
  const items = [...picked.value]
  await props.approve(items)
  isPending.value = false
  dialog.value?.close()
}
</script>

<template>
  <button class="btn" type="button" @click="open">
    <AppIcon name="check" />일괄 승인<template v-if="passed.length"> (통과 {{ passed.length }}개)</template>
  </button>
  <AppDialog ref="dialog" title="일괄 승인">
    <p v-if="passed.length">통과 {{ passed.length }}개: {{ passed.map((item) => item.requirement).join(', ') }}</p>
    <template v-if="others.length">
      <p class="small">아래 요청은 이유를 확인한 것만 골라 승인합니다.</p>
      <ul class="items">
        <li v-for="item in others" :key="item.id">
          <span>
            <strong>{{ item.requirement }}</strong> <span class="tag">{{ findVerdict(item.verdict).label }}</span>
            <span v-for="(reason, index) in item.verdict_detail?.reasons ?? []" :key="index" class="small muted why">
              {{ reason.package }}: {{ reason.message }}
            </span>
          </span>
          <button class="toggle" type="button" :aria-pressed="checked.includes(item.id)" @click="toggle(item.id)">확인함</button>
        </li>
      </ul>
    </template>
    <p class="small muted">승인할 때마다 파일이 변경되므로 하나씩 다시 판정합니다. 결과가 나빠진 요청은 승인하지 않고 남겨 둡니다.</p>
    <div class="actions actions--end">
      <button class="btn" type="button" :disabled="isPending" @click="dialog.close()">닫기</button>
      <button class="btn btn--main" type="button" :disabled="isPending || !picked.length" @click="send">
        <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '승인하는 중' : `${picked.length}개 승인` }}
      </button>
    </div>
  </AppDialog>
</template>

<style scoped>
.items { display: grid; gap: 8px; }
.items li { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.items .toggle { flex: none; }
.why { display: block; }
</style>
