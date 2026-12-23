<script setup>
import SentenceLines from '@/components/SentenceLines.vue'
import { vReveal } from '@/composables/reveal'

// 홈의 구역. 제목과 한 문장을 가운데에 두고 간격을 모두 같게 한다.
defineProps({
  title: { type: String, required: true },
  lead: { type: String, default: '' },
  // 제목 위의 작은 색 글자
  eyebrow: { type: String, default: '' },
  tint: { type: Boolean, default: false },
})
</script>

<template>
  <section class="home-section" :class="{ 'home-section--tint': tint }">
    <div class="home-section__in">
      <header v-reveal class="home-section__head">
        <span v-if="eyebrow" class="home-section__eyebrow">{{ eyebrow }}</span>
        <h2>{{ title }}</h2>
        <p v-if="lead"><SentenceLines :text="lead" /></p>
      </header>
      <slot />
    </div>
  </section>
</template>

<style scoped>
.home-section--tint { background: var(--brand-tint); }
.home-section__in { display: grid; gap: clamp(28px, 4vw, 48px); max-width: var(--frame); margin-inline: auto; padding: clamp(64px, 8vw, 112px) var(--gutter); }
.home-section__head { display: grid; justify-items: center; gap: 12px; text-align: center; }
.home-section__eyebrow { color: var(--brand); font-size: var(--fs-small); font-weight: 800; letter-spacing: 0.08em; }
h2 { margin: 0; font-size: clamp(28px, 3.4vw, 46px); line-height: 1.25; font-weight: 800; letter-spacing: -0.04em; }
p { max-width: 34em; margin: 0; color: var(--ink-2); font-size: var(--fs-lead); text-wrap: balance; }
</style>
