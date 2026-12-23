<script setup>
import { computed, onBeforeUnmount, ref, useId, watch } from 'vue'
import { listPackages } from '@/api/packages'
import FormField from '@/components/FormField.vue'
import { searchText } from '@/views/projects/pickedPackages'
import { plainSummary } from './plainNames'

// 이름이나 용도를 입력하면 수집한 패키지에서 찾아 보여주는 입력란. 목록에 없는 이름도 그대로 입력할 수 있다.
defineOptions({ inheritAttrs: false })
const props = defineProps({
  // 목록에서 고르지 않고 Enter를 눌렀을 때 폼을 제출하지 않고 enter 이벤트를 보낸다.
  catchEnter: { type: Boolean, default: false },
})
const emit = defineEmits(['pick', 'enter'])
const model = defineModel({ type: String, required: true })

const SEARCH_DELAY = 250
const MAX_OPTIONS = 8

const listId = useId()
const root = ref(null)
const options = ref([])
const isOpen = ref(false)
const active = ref(-1)
const isShown = computed(() => isOpen.value && options.value.length > 0)
let timer
let latest = 0

function close() {
  clearTimeout(timer)
  latest += 1
  isOpen.value = false
  active.value = -1
}

async function search(q) {
  const current = ++latest
  try {
    const { data } = await listPackages({ q })
    if (current !== latest) return
    options.value = data.results.slice(0, MAX_OPTIONS)
    active.value = -1
    // 적은 이름과 같은 패키지가 있으면 더 고를 것이 없다. 목록이 아래 입력란을 가리지 않게 연다.
    const typed = q.toLowerCase().replace(/[-_.]+/g, '-')
    isOpen.value = !options.value.some((option) => option.normalized_name === typed)
  } catch {
    // 자동완성은 도움일 뿐이므로 실패하면 직접 입력하게 둔다.
    if (current === latest) close()
  }
}

// 사용자가 입력할 때만 찾는다. 화면이 값을 채운 때는 목록을 열지 않는다.
function onInput(event) {
  clearTimeout(timer)
  const q = searchText(event.target.value)
  if (!q) {
    close()
    return
  }
  timer = setTimeout(() => search(q), SEARCH_DELAY)
}

function pick(option) {
  close()
  emit('pick', option)
}

function onKeydown(event) {
  // 한글을 조합하는 중의 Enter는 글자를 확정하는 키이다.
  if (event.isComposing) return
  if (event.key === 'Enter') {
    if (isShown.value && active.value >= 0) {
      event.preventDefault()
      pick(options.value[active.value])
    } else if (props.catchEnter) {
      event.preventDefault()
      close()
      emit('enter')
    }
  } else if (event.key === 'Escape' && isShown.value) {
    event.preventDefault()
    close()
  } else if (isShown.value && (event.key === 'ArrowDown' || event.key === 'ArrowUp')) {
    event.preventDefault()
    const step = event.key === 'ArrowDown' ? 1 : -1
    const from = active.value < 0 && step < 0 ? 0 : active.value
    active.value = (from + step + options.value.length) % options.value.length
  }
}

function onFocusout(event) {
  if (!root.value.contains(event.relatedTarget)) close()
}

watch(active, (index) => {
  if (index >= 0) document.getElementById(`${listId}-${index}`)?.scrollIntoView({ block: 'nearest' })
}, { flush: 'post' })
onBeforeUnmount(close)
</script>

<template>
  <div ref="root" class="combobox" @focusout="onFocusout">
    <FormField
      v-model="model"
      v-bind="$attrs"
      role="combobox"
      autocomplete="off"
      autocapitalize="none"
      spellcheck="false"
      aria-autocomplete="list"
      :aria-expanded="isShown"
      :aria-controls="listId"
      :aria-activedescendant="isShown && active >= 0 ? `${listId}-${active}` : undefined"
      @input="onInput"
      @keydown="onKeydown"
    />
    <!-- 누르는 동안 입력란의 초점을 잃지 않게 한다. -->
    <ul v-show="isShown" :id="listId" class="options" role="listbox" aria-label="찾은 패키지" @mousedown.prevent>
      <li
        v-for="(option, index) in options"
        :id="`${listId}-${index}`"
        :key="option.normalized_name"
        class="option"
        role="option"
        :aria-selected="index === active"
        @click="pick(option)"
      >
        <strong>{{ option.name }}</strong>
        <span class="small muted">{{ plainSummary(option.normalized_name) || option.summary || '설명 없음' }}</span>
      </li>
    </ul>
    <p class="sr-only" role="status">{{ isShown ? `패키지 ${options.length}개를 찾았습니다.` : '' }}</p>
  </div>
</template>

<style scoped>
.combobox {
  position: relative;
}

.options {
  position: absolute;
  z-index: 10;
  top: 100%;
  right: 0;
  left: 0;
  max-height: 320px;
  margin-top: 4px;
  overflow-y: auto;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--ground);
  box-shadow: 0 8px 24px rgb(23 33 43 / 0.14);
}

.option {
  display: grid;
  min-height: 44px;
  padding: 8px 12px;
  cursor: pointer;
}

.option .small {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.option:hover,
.option[aria-selected='true'] {
  background: var(--brand-tint);
}
</style>
