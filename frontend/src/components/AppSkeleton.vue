<script setup>
// 내용을 불러오는 동안 실제 화면과 같은 배치의 빈 자리를 보여준다. 0.2초 안에 끝나면 번쩍이지 않게 자리만 잡고 그리지 않는다.
defineProps({
  // posts: 글 목록, table: 표, cards: 프로젝트 목록, project: 프로젝트 상세, analysis: 분석 결과, article: 글과 패키지 상세, rows: 짧은 목록
  kind: { type: String, required: true },
  rows: { type: Number, default: 3 },
})
</script>

<template>
  <div class="skeleton">
    <p class="sr-only" role="status">불러오는 중</p>
    <div aria-hidden="true">
      <template v-if="kind === 'posts'">
        <i class="small" style="width: 5em" />
        <div v-for="n in rows" :key="n" class="post">
          <i class="lead" :style="{ width: n % 2 ? '45%' : '60%' }" />
          <i class="tagline" style="width: 38%" />
          <i class="small" style="width: 26%" />
        </div>
      </template>
      <template v-else-if="kind === 'table'">
        <i class="small" style="width: 16em" />
        <div v-for="n in rows" :key="n" class="cells">
          <div>
            <i class="name" :style="{ width: n % 2 ? '30%' : '42%' }" />
            <i style="width: 80%" />
          </div>
          <div>
            <i class="lead" style="width: 45%" />
            <i class="small" style="width: 70%" />
          </div>
          <div><i class="tagline" style="width: 75%" /></div>
        </div>
      </template>
      <div v-else-if="kind === 'cards'" class="cards">
        <div v-for="n in rows" :key="n" class="card">
          <i class="name" style="width: 50%" />
          <i class="tagline" style="width: 80%" />
          <i class="bar" />
          <i class="small" style="width: 60%" />
        </div>
      </div>
      <template v-else-if="kind === 'analysis'">
        <i class="title" style="width: 5em" />
        <i class="key" style="width: 7em" />
        <i class="lead" style="width: 45%" />
        <i class="bar" />
        <i class="key" style="width: 40%" />
        <i v-for="n in 3" :key="n" class="small" style="width: 30%" />
        <i class="control" />
      </template>
      <template v-else-if="kind === 'project'">
        <i class="title" style="width: 40%" />
        <div class="sides">
          <div>
            <i class="lead" style="width: 7em" />
            <i class="box" />
            <i class="box" />
            <i class="lead" style="width: 9em" />
            <i class="control" />
          </div>
          <div>
            <i class="lead" style="width: 6em" />
            <i style="width: 90%" />
            <i style="width: 70%" />
            <i style="width: 80%" />
          </div>
        </div>
      </template>
      <template v-else-if="kind === 'article'">
        <i class="title" style="width: 55%" />
        <i class="small" style="width: 30%" />
        <i v-for="n in 4" :key="n" :style="{ width: n === 4 ? '35%' : '65%' }" />
      </template>
      <div v-for="n in kind === 'rows' ? rows : 0" :key="n" class="post">
        <i style="width: 40%" />
        <i class="bar" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.skeleton { animation: appear 0.15s 0.2s both; }
.skeleton > div { display: grid; gap: 16px; animation: breathe 1.6s 0.4s ease-in-out infinite; }
/* 막대의 높이는 그 자리에 올 글자의 줄 높이와 같다. 보이는 부분은 글자 크기만큼만 칠한다. */
i {
  --size: var(--fs-body);
  display: block; max-width: 100%; height: calc(var(--size) * 1.6);
  background: linear-gradient(var(--unknown-bg), var(--unknown-bg)) center / 100% 62% no-repeat;
}
.small { --size: var(--fs-small); }
.lead { --size: var(--fs-lead); }
.name { --size: var(--fs-name); }
.title { --size: var(--fs-h1); height: calc(var(--size) * 1.25); }
.key { --size: calc(var(--fs-key) * 1.1); }
.tagline { --size: calc(var(--fs-small) * 1.3); }
.tagline, .bar, .box, .control { border-radius: var(--radius); background-size: 100% 100%; }
.bar { height: 16px; }
.box { height: 100px; border-radius: 12px; }
.control { width: 10em; height: var(--control); }
.post { display: grid; gap: 8px; padding-block: 22px; border-bottom: 1px solid var(--line); }
.cells { display: grid; grid-template-columns: 62fr 22fr 16fr; gap: 10px; padding-block: 18px; border-bottom: 1px solid var(--line); }
.cards { display: grid; gap: 12px; }
.card { display: grid; gap: 12px; padding: 18px 20px; border: 1px solid var(--line); border-radius: 12px; }
.sides { display: grid; gap: 48px; }
.sides > div { display: grid; align-content: start; gap: 16px; padding-top: 36px; }
@media (min-width: 768px) { .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (min-width: 1012px) { .sides { grid-template-columns: minmax(0, 1fr) 420px; } }
@keyframes appear { from { opacity: 0; } }
@keyframes breathe { 50% { opacity: 0.55; } }
@media (min-width: 1012px) { .post > .small { display: none; } }
@media (prefers-reduced-motion: reduce) { .skeleton > div { animation: none; } }
</style>
