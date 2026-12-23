<script setup>
// flask 3.1.3을 설치하면 실제로 함께 설치되는 패키지 (PyPI 기준, Python 3.10 이상)
const names = ['werkzeug', 'jinja2', 'click', 'itsdangerous', 'blinker', 'markupsafe']
const packages = names.map((name, index) => ({ name, y: 88 + index * 65 }))
const label = `flask를 설치하면 ${names.join(', ')} ${names.length}개가 함께 설치됩니다`
</script>

<template>
  <svg class="map" viewBox="0 0 640 460" role="img" :aria-label="label">
    <text class="map__label" y="30">flask 하나를 설치하면</text>
    <text class="map__label" x="330" y="30">{{ names.length }}개가 함께 깔립니다</text>
    <path v-for="({ name, y }, index) in packages" :key="name" class="map__line" pathLength="1" :style="{ '--order': index }" :d="`M196 250C262 250 262 ${y} 330 ${y}`" />
    <rect class="map__root" y="190" width="196" height="120" rx="14" />
    <text class="map__root-name" x="98" y="263">flask</text>
    <g v-for="({ name, y }, index) in packages" :key="name" class="map__node" :style="{ '--order': index }">
      <rect :class="index % 2 ? 'map__sand' : 'map__blue'" x="330" :y="y - 27" width="292" height="54" rx="10" />
      <circle class="map__dot" cx="330" :cy="y" r="7" />
      <text class="map__name" x="476" :y="y + 9">{{ name }}</text>
    </g>
  </svg>
</template>

<style scoped>
.map { display: block; width: 100%; height: auto; font-family: inherit; text-anchor: middle; }
.map__label { fill: var(--ink); font-size: 30px; font-weight: 800; letter-spacing: -0.03em; text-anchor: start; }
.map__line { fill: none; stroke: #7d8bd0; stroke-width: 3.5; }
.map__root, .map__dot { fill: var(--brand); }
.map__root-name { fill: var(--on-brand); font-size: 40px; font-weight: 800; }
/* 첫 화면 블록 그림과 같은 연보라와 크림색 */
.map__blue { fill: #c3cdfa; }
.map__sand { fill: #efe9dc; }
.map__name { fill: #1f2650; font-size: 26px; font-weight: 700; }
/* 화면에 들어오면 선이 하나씩 뻗고 끝에 패키지 이름이 나타난다. */
.map.reveal .map__line { stroke-dasharray: 1; stroke-dashoffset: 1; }
.map.reveal .map__node { opacity: 0; }
.map.reveal--in .map__line { stroke-dashoffset: 0; transition: stroke-dashoffset 0.5s ease-out calc(0.4s + var(--order) * 0.18s); }
.map.reveal--in .map__node { opacity: 1; transition: opacity 0.3s ease-out calc(0.75s + var(--order) * 0.18s); }
</style>
