
<script setup>
import { ref } from 'vue'
import './idor.css'

const userId = ref(1)
const loading = ref(false)
const error = ref('')
const result = ref(null)
const activeSection = ref('intro')
const mode = ref('safe')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' }
]

async function runLab() {
  loading.value = true
  error.value = ''
  result.value = null

  try {
    const response = await fetch(
  mode.value === 'safe'
    ? `/api/labs/idor/profile/${userId.value}`
    : `/api/labs/idor/vulnerable/profile/${userId.value}`
    )

    const body = await response.json()

    if (!response.ok) {
      throw new Error(body.error || '조회 실패')
    }

    result.value = body
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="content lab-content">
    <div class="lab-heading">
      <h1>IDOR</h1>
      <p>안전하지 않은 직접 객체 참조</p>
    </div>

    <nav class="lesson-tabs">
      <button
        v-for="item in sections"
        :key="item.id"
        class="lesson-tab"
        :class="{ active: activeSection === item.id }"
        @click="activeSection = item.id"
      >
        <span>{{ item.number }}</span>
        {{ item.label }}
      </button>
    </nav>

    <section v-if="activeSection === 'intro'">
      <article class="idor-panel">
        <h2>IDOR란?</h2>
        <p>
          사용자가 객체의 식별자를 변경하여
          접근 권한이 없는 데이터에 접근할 수 있는
          취약점입니다.
        </p>
      </article>
    </section>

    <section v-else-if="activeSection === 'cause'">
      <article class="idor-panel">
        <h2>발생 원인</h2>
        <p>
          서버가 요청된 데이터에 대한 사용자의
          접근 권한을 확인하지 않을 때 발생합니다.
        </p>

        <h3>대응 방법</h3>
        <p>
          서버에서 사용자 인증 및 객체별
          접근 권한을 검증해야 합니다.
        </p>
      </article>
    </section>

    <section v-else>
      <article class="idor-panel">
        <h2>사용자 프로필 조회 실습</h2>
        <p>현재 실습 사용자 ID: 1</p>
<select v-model="mode">
  <option value="safe">안전한 방식</option>
  <option value="vulnerable">취약한 방식</option>
</select>
        <input
          v-model.number="userId"
          type="number"
          min="1"
        />

        <button
          class="idor-button"
          @click="runLab"
          :disabled="loading"
        >
          {{ loading ? '조회 중...' : '프로필 조회' }}
        </button>

        <h3>요청 미리보기</h3>
        <pre>GET /api/labs/idor/{{ mode === 'safe' ? '' : 'vulnerable/' }}profile/{{ userId }}</pre>

        <p v-if="error" class="idor-error">
          {{ error }}
        </p>

        <div v-if="result">
          <h3>조회 결과</h3>
          <p>ID: {{ result.id }}</p>
          <p>계정: {{ result.account }}</p>
          <p>설명: {{ result.description }}</p>
        </div>
      </article>
    </section>
  </div>
</template>
