<script setup>
import { computed, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { showToast } from '@/composables/useToast'

// GitHub처럼 파일 이름, 줄 수, 복사 단추, 줄 번호를 보여 주는 코드 상자
const props = defineProps({
  code: { type: String, required: true },
  filename: { type: String, required: true },
})

const lines = computed(() =>
  props.code.replace(/\n$/, '').split('\n').map((text) => {
    if (text.startsWith('#')) return { comment: text }
    // "이름==버전"은 버전 부분만 눈에 띄게 한다.
    const at = text.indexOf('==')
    return at < 0 ? { text } : { text: text.slice(0, at), version: text.slice(at) }
  }),
)

const copyError = ref('')
async function copy() {
  copyError.value = ''
  try {
    await navigator.clipboard.writeText(props.code)
    showToast('복사했습니다.')
  } catch {
    copyError.value = '복사하지 못했습니다. 내용을 직접 선택해서 복사하세요.'
  }
}
</script>

<template>
  <figure class="codeblock">
    <figcaption class="codeblock__head">
      <AppIcon name="file" :size="18" />
      <strong class="codeblock__name">{{ filename }}</strong>
      <span class="codeblock__count">{{ lines.length }}줄</span>
      <button class="btn btn--small btn--text codeblock__copy" type="button" @click="copy"><AppIcon name="copy" :size="18" />복사</button>
    </figcaption>
    <pre tabindex="0" :aria-label="`${filename} 내용`"><code><span
      v-for="(line, index) in lines"
      :key="index"
      class="codeblock__line"
    ><span v-if="line.comment" class="codeblock__comment">{{ line.comment }}</span><template v-else>{{ line.text }}<span v-if="line.version" class="codeblock__version">{{ line.version }}</span></template>{{ '\n' }}</span></code></pre>
    <ErrorText v-if="copyError">{{ copyError }}</ErrorText>
  </figure>
</template>

<style scoped>
.codeblock { min-width: 0; margin: 0; overflow: hidden; border: 1px solid var(--line); border-radius: var(--radius); background: var(--ground); }
.codeblock__head { display: flex; align-items: center; gap: 8px; padding: 6px 8px 6px 14px; border-bottom: 1px solid var(--line); background: #f6f8fa; font-size: var(--fs-small); }
.codeblock__name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.codeblock__count { color: var(--ink-2); white-space: nowrap; }
.codeblock__copy { flex: none; margin-left: auto; }
.codeblock pre code, .codeblock pre { font-family: ui-monospace, Consolas, "Pretendard Variable", monospace; }
.codeblock pre { max-height: min(440px, 60svh); margin: 0; padding: 8px 0; overflow: auto; font-size: var(--fs-small); line-height: 1.6; }
.codeblock code { display: block; width: max-content; min-width: 100%; counter-reset: line; }
.codeblock__line { display: block; padding-right: 16px; white-space: pre; }
.codeblock__line:hover { background: var(--brand-tint); }
.codeblock__line::before {
  counter-increment: line; content: counter(line); display: inline-block; width: 3.5em; margin-right: 1em; padding-right: 0.8em;
  text-align: right; color: #6a7480; border-right: 1px solid var(--line); user-select: none;
}
.codeblock__comment { color: #6a7480; }
.codeblock__version { color: var(--brand); font-weight: 700; }
</style>
