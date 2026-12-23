<script setup>
import { ref } from 'vue'
import { getBaseline } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { saveFile } from '@/composables/saveFile'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'

const props = defineProps({
  projectId: { type: String, required: true },
  // 최신 분석에 취약점이 남아 있으면 내보내기 전에 알린다. 막지는 않는다.
  isVulnerable: { type: Boolean, default: false },
})

const baseline = ref(null)
const copyMessage = ref('')
const { isPending, message, submit } = useSubmit(async (type) => {
  baseline.value = null
  copyMessage.value = ''
  baseline.value = (await getBaseline(props.projectId, type)).data
})

async function copy() {
  copyMessage.value = ''
  try {
    await navigator.clipboard.writeText(baseline.value.content)
    showToast('복사했습니다.')
  } catch {
    copyMessage.value = '복사하지 못했습니다. 내용을 직접 선택해서 복사하세요.'
  }
}

</script>

<template>
  <section class="section stack">
    <h2 class="h2">팀 기준 내보내기</h2>
    <p class="muted">최신 의존성 파일로 팀원과 AI 도구가 함께 쓸 버전 기준을 만듭니다.</p>
    <p v-if="isVulnerable" class="warn"><AppIcon name="alert" />최신 분석에서 취약한 패키지가 나왔습니다. 버전을 바꾼 뒤 내보내는 것을 권합니다.</p>
    <div class="actions files">
      <button class="btn" type="button" :disabled="isPending" @click="submit('constraints')">
        <AppIcon name="file" />constraints.txt
      </button>
      <button class="btn" type="button" :disabled="isPending" @click="submit('agents')">
        <AppIcon name="file" />AGENTS.md 문구
      </button>
    </div>
    <p v-if="isPending" class="making" role="status"><span class="spinner" aria-hidden="true" />만드는 중</p>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div v-if="baseline" class="panel stack">
      <p class="lines" v-if="baseline.type === 'agents'">
        <span>AI 코딩 도구에 팀 기준을 알려 주는 문구입니다. </span>
        <span>프로젝트의 AGENTS.md 파일에 붙여 넣으세요. </span>
      </p>
      <p v-else class="lines">
        <span>설치할 버전의 범위를 정하는 파일입니다. </span>
        <span>requirements.txt와 같은 폴더에 넣고 아래 명령으로 설치하세요. </span>
        <span><code>pip install -r requirements.txt -c constraints.txt</code></span>
      </p>
      <pre class="content" tabindex="0" :aria-label="baseline.filename">{{ baseline.content }}</pre>
      <div class="actions">
        <button class="btn" type="button" @click="copy"><AppIcon name="copy" />복사</button>
        <button v-if="baseline.type === 'constraints'" class="btn" type="button" @click="saveFile(baseline.content, baseline.filename)">
          <AppIcon name="download" />파일로 저장
        </button>
      </div>
      <p v-if="copyMessage" role="status">{{ copyMessage }}</p>
    </div>
  </section>
</template>

<style scoped>
/* 좁은 화면에서 파일 이름이 글자 중간에서 끊기지 않게 한다. */
@media (max-width: 479px) {
  .files {
    grid-template-columns: 1fr;
  }
}

.warn {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--review);
  font-weight: 600;
}

.making {
  display: flex;
  align-items: center;
  gap: 8px;
}

.content {
  margin: 0;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
