<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { CATEGORIES, searchTemplates } from './templates'

// 검색 칸을 누르면 추천 항목이 아래에 뜨고, Enter나 클릭으로 더한다. 화면의 다른 부분은 바뀌지 않는다.
const props = defineProps({
  templates: { type: Array, required: true },
  picked: { type: Array, required: true },
})
const emit = defineEmits(['toggle'])

const text = ref('')
const isOpen = ref(false)
const active = ref(-1)
const list = ref(null)

// 검색어가 없으면 자주 쓰는 항목을 분류 순서로 보여준다.
const options = computed(() => {
  if (text.value.trim()) return searchTemplates(props.templates, text.value)
  return CATEGORIES.flatMap(({ value, label }) =>
    props.templates
      .filter((item) => item.category === value && item.is_popular)
      .map((item, index) => ({ item, alias: '', heading: index ? '' : label })),
  )
})

watch(text, () => {
  isOpen.value = true
  active.value = text.value.trim() ? 0 : -1
})

async function move(step) {
  isOpen.value = true
  const count = options.value.length
  if (!count) return
  active.value = (active.value + step + count) % count
  await nextTick()
  list.value?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' })
}

// Enter는 더하기만 한다. 빼기는 클릭이나 고른 항목의 × 버튼으로 한다.
function choose() {
  const found = isOpen.value && options.value[active.value]
  if (!found) return
  if (!props.picked.includes(found.item.key)) emit('toggle', found.item.key)
  text.value = ''
}

function close() {
  isOpen.value = false
  active.value = -1
}
</script>

<template>
  <div class="search" @focusout="(event) => !event.currentTarget.contains(event.relatedTarget) && close()">
    <label class="sr-only" for="gitignore-search">항목 검색</label>
    <AppIcon name="search" />
    <input
      id="gitignore-search"
      v-model="text"
      class="input"
      type="search"
      role="combobox"
      aria-controls="gitignore-options"
      :aria-expanded="isOpen"
      :aria-activedescendant="active >= 0 && isOpen ? `gitignore-option-${active}` : undefined"
      maxlength="50"
      autocomplete="off"
      autocapitalize="none"
      spellcheck="false"
      placeholder="운영체제, 언어, 편집기, AI 에이전트 검색"
      @focus="isOpen = true"
      @click="isOpen = true"
      @keydown.down.prevent="move(1)"
      @keydown.up.prevent="move(-1)"
      @keydown.enter.prevent="choose"
      @keydown.esc="close"
    />
    <ul v-show="isOpen" id="gitignore-options" ref="list" class="options" role="listbox" aria-label="추가할 항목">
      <li v-if="!options.length" class="empty muted">'{{ text.trim() }}'에 맞는 항목이 없습니다. 영어 이름으로 찾아보세요.</li>
      <template v-for="({ item, alias, heading }, index) in options" :key="item.key">
        <li v-if="heading" class="heading" role="presentation">{{ heading }}</li>
        <li
          :id="`gitignore-option-${index}`"
          class="option"
          role="option"
          tabindex="-1"
          :aria-selected="index === active"
          @mousedown.prevent
          @click="emit('toggle', item.key)"
        >
          <span>{{ item.name }}<span v-if="alias" class="small muted alias">{{ alias }}</span></span>
          <span v-if="picked.includes(item.key)" class="small added"><AppIcon name="check" :size="16" />추가됨</span>
        </li>
      </template>
    </ul>
  </div>
</template>

<style scoped>
.search { position: relative; }
.search > .app-icon { position: absolute; top: calc(var(--control) / 2); left: 16px; color: var(--ink-2); transform: translateY(-50%); }
.input { width: 100%; padding-left: 46px; background: var(--ground); }
.options { position: absolute; z-index: 10; top: calc(100% + 6px); right: 0; left: 0; max-height: 340px; overflow-y: auto; border: 1px solid var(--line); border-radius: var(--radius); background: var(--ground); box-shadow: 0 12px 28px rgb(0 0 0 / 14%); }
.heading { padding: 10px 16px 4px; color: var(--ink-2); font-size: var(--fs-small); font-weight: 700; }
.option { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 44px; padding: 0 16px; cursor: pointer; }
.option:hover, .option[aria-selected='true'] { background: var(--brand-tint); }
.alias { margin-left: 8px; }
.added { display: inline-flex; flex: none; align-items: center; gap: 4px; color: var(--brand); font-weight: 700; }
.empty { padding: 12px 16px; }
</style>
