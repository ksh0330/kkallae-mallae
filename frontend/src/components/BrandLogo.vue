<script setup>
import { BRAND_NAME } from '@/brand'
</script>

<template>
  <svg class="brand-logo" viewBox="4 6 92 84" role="img" :aria-label="BRAND_NAME">
    <path
      fill="currentColor"
      d="M38.9 15H44V20.3H38.9V27.3H32V8H38.9ZM38.9 39.6H18.5V40.8H40.2V46H11.6V34.8H32.2V33.7H11.5V28.6H38.9ZM10.5 27.5 6 23.4Q8.9 21.6 10.3 19.7Q11.7 17.7 12.1 14.9H7.9V9.7H18.7Q18.7 14 18 17Q17.3 20.1 15.6 22.6Q13.8 25.2 10.5 27.5ZM22.1 27.9 17.4 24.2Q20.2 22.1 21.6 20Q23 17.9 23.5 14.9H20.1V9.7H30.3Q30.2 14.1 29.5 17.2Q28.8 20.4 27 23Q25.2 25.6 22.1 27.9Z"
    />
    <path
      fill="var(--brand-soft)"
      d="M38.8 56.8H44V62.3H38.8V68.9H31.4V50H38.8ZM26.7 67.9H6V51.6H26.7ZM13.2 62.7H19.4V56.8H13.2ZM38.8 81.5H17.4V82.8H39.8V88H10.2V76.7H31.5V75.3H10.2V70.3H38.8Z"
    />
    <path
      fill="none"
      stroke="currentColor"
      stroke-width="8"
      d="M50 12H67V46H54V84H69M77 11V85M90 8V88M77 47H90"
    />
  </svg>
</template>

<style scoped>
.brand-logo {
  display: block;
  width: auto;
  height: 40px;
}
</style>
