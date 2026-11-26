
<script setup>
import { ref } from 'vue'
import '../sqli/sqli.css'
import './idor.css'
const userId = ref(1)
const loading = ref(false)
const error = ref('')
const result = ref(null)
const responseStatus = ref('')
const responseBody = ref(null)
const failCount = ref(0)
const hintLevel = ref(0)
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
responseStatus.value = ''
responseBody.value = null

  try {
    const response = await fetch(
  mode.value === 'safe'
    ? `/api/labs/idor/profile/${userId.value}`
    : `/api/labs/idor/vulnerable/profile/${userId.value}`
    )

    const body = await response.json()

responseStatus.value = `${response.status} ${response.statusText}`
responseBody.value = body
    if (body.success === false) {
        failCount.value += 1
        hintLevel.value = Math.floor(failCount.value / 2)
    }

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
  <div>
    <div class="eyebrow">
      <span class="eyebrow-dot"></span>
      HANDS-ON LAB / IDOR
    </div>
    <h1>GET 방식 IDOR</h1>
    <p>객체별 접근 권한 검증의 중요성을 확인합니다.</p>
  </div>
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

    <section v-if="activeSection === 'intro'"
         class="reading-section">

  <article class="panel reading-hero">
    <div class="eyebrow">01 · OVERVIEW</div>
    <h2>IDOR란?</h2>
    <p>
      IDOR(Insecure Direct Object Reference)는
      객체별 접근 권한 검증이 누락되어 발생하는
      웹 보안 취약점입니다.
    </p>
    <p>
      이 페이지에서는 사용자 프로필 조회를 통해
      접근 권한 검증의 중요성을 학습합니다.
    </p>
  </article>
<article class="panel reading-hero">
    <h2>공격 방법</h2>
    <p>
        객체 식별자에 대한 접근 권한 검증이
        누락되면 다른 사용자의 정보가
        노출될 수 있습니다.
    </p>
    <p>
        본 실습에서는 교육용 사용자 데이터를
        활용하여 안전한 방식과 취약한 방식의
        응답 차이를 비교합니다.
    </p>
</article>
  <div class="reading-cards">
  <article class="panel">
    <div class="idor-card-icon">⌕</div>
    <h3>무엇이 노출될 수 있나요?</h3>
    <p>
      사용자 개인정보, 계정 정보,
      주문 내역 등이 노출될 수 있습니다.
      실제 피해 범위는 서버의 접근 권한
      검증 방식에 따라 달라집니다.
    </p>
  </article>

  <article class="panel">
    <div class="idor-card-icon">↗</div>
    <h3>왜 알아야 하나요?</h3>
    <p>
      사용자 인증과 객체별 접근 권한 검증의
      차이를 이해하고 안전한 데이터 접근
      제어 방법을 학습할 수 있습니다.
    </p>
  </article>
</div>

</section>

    <section v-else-if="activeSection === 'cause'"
         class="reading-section">

  <article class="panel reading-hero">
    <div class="eyebrow">02 · ROOT CAUSE</div>

    <h2>객체별 접근 권한을 검증하지 않는 것이 원인입니다.</h2>

    <p>
      서버가 사용자의 인증 여부만 확인하고
      요청한 데이터에 대한 접근 권한을 검증하지
      않을 때 IDOR 취약점이 발생합니다.
    </p>
  </article>

  <article class="panel cause-panel">

    <div class="cause-item">
      <span>A</span>
      <h3>객체별 접근 권한 검증 누락</h3>
      <p>
        요청한 데이터에 접근할 권한이 있는지
        서버에서 확인하지 않는 경우입니다.
      </p>
    </div>

    <div class="cause-item">
      <span>B</span>
      <h3>사용자 입력값에 대한 과도한 신뢰</h3>
      <p>
        사용자가 전달한 객체 식별자를 신뢰하고
        별도의 권한 검증을 수행하지 않는 경우입니다.
      </p>
    </div>

  </article>

  <div class="reading-callout defense-callout">
    <span>안전한 처리</span>
    <p>
      서버에서 사용자 인증과 객체별 접근 권한을
      검증하고 권한이 없는 요청은 차단해야 합니다.
    </p>
  </div>

</section>

    <section v-else class="idor-practice-layout">
  <article class="panel objective-panel idor-goal">
    <div class="panel-title">
      <span class="panel-icon target-icon">◎</span>
      <div>
        <h2>실습 목표</h2>
        <p>객체별 접근 권한 검증에 따른 조회 결과를 비교해 보세요.</p>
      </div>
    </div>

    <div class="objective-steps">
      <div>
        <span>01</span>
        <p>본인의 프로필을 조회합니다.</p>
      </div>
      <div>
        <span>02</span>
        <p>접근 권한 검증 방식을 비교합니다.</p>
      </div>
      <div>
        <span>03</span>
        <p>요청과 응답 결과를 확인합니다.</p>
      </div>
    </div>
  </article>

<aside class="panel idor-info">
  <h3>취약점 정보</h3>
  <p>분류</p>
  <strong>Broken Access Control</strong>

  <p>요청 방식</p>
  <strong>GET · HTTP GET</strong>

  <p>대상 기능</p>
  <strong>사용자 프로필 조회</strong>

  <hr />

  <h3>✦ 학습 힌트</h3>
  <p>실습 실패 횟수: {{ failCount }}회</p>

<p v-if="hintLevel === 0">
    사용자 인증과 객체별 접근 권한 검증은
    서로 다른 보안 절차입니다.
</p>

<p v-else-if="hintLevel === 1">
    힌트 1. 인증과 인가의 차이를 생각해 보세요.
</p>

<p v-else-if="hintLevel === 2">
    힌트 2. 서버에서 객체별 접근 권한을
    검증하는지 확인해 보세요.
</p>

<p v-else>
    힌트 3. 요청한 객체의 소유자와
    현재 사용자를 비교하는 것이 중요합니다.
</p>
  <p>
    이 실습은 로컬 교육 환경에서만 사용하세요.
  </p>
</aside>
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
        <div v-if="responseStatus">
    <h3>HTTP 응답</h3>
    <p>상태 코드: {{ responseStatus }}</p>

    <h3>응답 본문</h3>
    <pre>{{ JSON.stringify(responseBody, null, 2) }}</pre>
    </div>
<div v-if="responseBody && typeof responseBody.success === 'boolean'"
     class="idor-result-box"
     :class="responseBody.success ? 'idor-success' : 'idor-fail'">

    <h3>실습 결과</h3>

    <p v-if="responseBody.success" style="color: #205b43;">
        실습 성공
    </p>

    <p v-else style="color: #b91c1c;">
        실습 목표 미달성
    </p>
</div>
<div v-if="responseBody && responseBody.success === true"
     class="idor-secure-code">
    <h3>Secure Code</h3>

    <p>
        서버에서 현재 사용자와 요청한 객체의
        접근 권한을 검증해야 합니다.
    </p>

    <pre>if user_id != current_user_id:
    return jsonify(
        error="접근 권한이 없습니다."
    ), 403</pre>

    <p>
        실제 서비스에서는 인증된 세션을 기반으로
        객체별 접근 권한을 확인해야 합니다.
    </p>
</div>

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