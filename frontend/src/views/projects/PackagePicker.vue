<script setup>
import { computed, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import PackageCombobox from '@/views/packages/PackageCombobox.vue'
import { plainSummary } from '@/views/packages/plainNames'
import PackageSuggestions from './PackageSuggestions.vue'
import { packageKey, splitPackages } from './pickedPackages'

// 새 프로젝트에 넣을 패키지를 여러 개 고른다. [{ requirement, purpose }]
const model = defineModel({ type: Array, required: true })
const MAX_PACKAGES = 20

const text = ref('')
const pickedNames = computed(() => model.value.map((item) => packageKey(item.requirement)))
const isFull = computed(() => model.value.length >= MAX_PACKAGES)

const checkText = (value) => {
  if (isFull.value) return `한 번에 ${MAX_PACKAGES}개까지 고를 수 있습니다.`
  // 용도로 찾는 중일 수 있으므로 한글은 틀렸다고 하지 않는다.
  if (/[가-힣ㄱ-ㅎㅏ-ㅣ]/.test(value)) return ''
  return splitPackages(value) ? '' : '패키지 이름을 확인해 주세요. 예: requests 또는 requests>=2.32'
}

function add(items) {
  const next = [...model.value]
  for (const item of items) {
    const key = packageKey(item.requirement)
    const index = next.findIndex((other) => packageKey(other.requirement) === key)
    // 같은 패키지를 다시 적으면 버전 조건을 바꾼 것으로 본다.
    if (index >= 0) next[index] = { ...next[index], requirement: item.requirement }
    else if (next.length < MAX_PACKAGES) next.push(item)
  }
  model.value = next
}

function addText() {
  const names = splitPackages(text.value)
  if (!names || isFull.value) return
  add(names.map((requirement) => ({ requirement, purpose: '' })))
  text.value = ''
}

function pick(item) {
  add([{ requirement: item.name, purpose: item.reason ?? '' }])
  text.value = ''
}

const describe = (item) => item.purpose || plainSummary(packageKey(item.requirement))
</script>

<template>
  <div class="stack">
    <div class="line">
      <PackageCombobox
        v-model="text"
        label="패키지 (선택)"
        name="package"
        placeholder="이름이나 용도로 찾기. 예: pandas, 엑셀"
        maxlength="500"
        :check="checkText"
        catch-enter
        @pick="pick"
        @enter="addText"
      />
      <button class="btn" type="button" :disabled="!splitPackages(text) || isFull" @click="addText">
        <AppIcon name="plus" />추가
      </button>
    </div>
    <ul v-if="model.length" class="picked" aria-label="고른 패키지">
      <li v-for="item in model" :key="item.requirement">
        <span>
          <strong>{{ item.requirement }}</strong>
          <span v-if="describe(item)" class="small muted what">{{ describe(item) }}</span>
        </span>
        <button
          class="btn btn--icon"
          type="button"
          :aria-label="`${item.requirement} 빼기`"
          title="빼기"
          @click="model = model.filter((other) => other !== item)"
        >
          <AppIcon name="close" />
        </button>
      </li>
    </ul>
    <details>
      <summary>용도별로 패키지 고르기</summary>
      <PackageSuggestions :picked="pickedNames" @pick="pick" />
    </details>
  </div>
</template>

<style scoped>
.line {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 10px;
}

.line > .btn {
  align-self: start;
  min-height: var(--control);
  margin-top: calc(var(--fs-label) * 1.6 + 6px);
}

@media (min-width: 1012px) {
  .line > .btn {
    margin-top: calc(var(--fs-label) * 1.6 + 8px);
  }
}

.picked li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-block: 8px;
  border-bottom: 1px solid var(--line);
}

.what {
  display: block;
}

summary {
  padding-block: 10px;
  font-weight: 600;
  cursor: pointer;
}
</style>
