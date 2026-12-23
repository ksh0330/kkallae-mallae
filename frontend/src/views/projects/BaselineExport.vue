<script setup>
import { ref } from 'vue'
import { getBaseline } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import CodeBlock from '@/components/CodeBlock.vue'
import CommandBlock from '@/components/CommandBlock.vue'
import ErrorText from '@/components/ErrorText.vue'
import { saveFile } from '@/composables/saveFile'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  projectId: { type: String, required: true },
  // 최신 분석에 취약점이 남아 있으면 내보내기 전에 알린다. 막지는 않는다.
  isVulnerable: { type: Boolean, default: false },
  // 고친 버전이 없어 버전을 바꿀 수 없는 경우
  isUnfixable: { type: Boolean, default: false },
})

const baseline = ref(null)
const { isPending, message, submit } = useSubmit(async (type) => {
  baseline.value = null
  baseline.value = (await getBaseline(props.projectId, type)).data
})
</script>

<template>
  <section class="section stack">
    <h2 class="h2">팀 버전 파일 받기</h2>
    <p v-if="isVulnerable" class="warn"><AppIcon name="alert" /><span>{{ isUnfixable ? '고친 버전이 아직 없는 취약점이 남아 있습니다.' : '취약한 패키지가 남아 있습니다. 버전을 바꾼 뒤 받는 것을 권합니다.' }}</span></p>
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
      </p>
      <CommandBlock v-if="baseline.type === 'constraints'" command="pip install -r requirements.txt -c constraints.txt" />
      <CodeBlock :code="baseline.content" :filename="baseline.filename" />
      <div v-if="baseline.type === 'constraints'" class="actions">
        <button class="btn" type="button" @click="saveFile(baseline.content, baseline.filename)">
          <AppIcon name="download" />파일 저장
        </button>
      </div>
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
</style>
