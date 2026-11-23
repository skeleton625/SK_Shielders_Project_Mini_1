<script setup>
import { onMounted, ref } from 'vue'

const health = ref('확인 중...')

onMounted(async () => {
  try {
    const response = await fetch('/api/health')
    const result = await response.json()
    health.value = response.ok
      ? `API ${result.status} · DB ${result.database}`
      : `API 연결 실패 · DB ${result.database}`
  } catch {
    health.value = '백엔드에 연결할 수 없습니다.'
  }
})
</script>

<template>
  <main>
    <p class="eyebrow">개발환경 준비 완료</p>
    <h1>Vue + Flask + MySQL</h1>
    <p class="description">프론트엔드와 백엔드가 분리된 기본 프로젝트입니다.</p>
    <div class="status"><span class="dot"></span>{{ health }}</div>
  </main>
</template>
