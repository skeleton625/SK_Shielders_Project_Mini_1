<script setup>
import { ref } from 'vue'
import './sqli.css'

const query = ref('')
const loading = ref(false)
const error = ref('')
const result = ref(null)
const activeSection = ref('intro')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

function encodeQuery(value) { return encodeURIComponent(value) }

async function runLab() {
  // Keep the previous result on screen while the request runs, so the card
  // isn't torn down (no flicker) and the page height doesn't shrink (no scroll jump).
  loading.value = true
  error.value = ''
  try {
    const response = await fetch(`/api/labs/sqli/get?name=${encodeURIComponent(query.value)}`)
    const body = await response.json()
    if (!response.ok) throw new Error(body.error || '요청을 처리하지 못했습니다.')
    result.value = body
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="content lab-content">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> SQL INJECTION</div><h1>GET 방식 SQL Injection</h1><p>검색 요청에 포함된 입력값이 SQL 쿼리에 어떻게 반영되는지 확인합니다.</p></div><span class="lab-badge"><span></span> 초급 · 5분</span></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="item in sections" :key="item.id" class="lesson-tab" :class="{ selected: activeSection === item.id }" @click="activeSection = item.id">
        <span>{{ item.number }}</span>{{ item.label }}
      </button>
    </nav>

    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">01 · OVERVIEW</div><h2>SQL Injection이란?</h2><p>SQL Injection(SQL 삽입)은 애플리케이션이 사용자 입력을 SQL 문장에 안전하지 않게 포함할 때 발생하는 취약점입니다. 공격자는 입력값을 통해 데이터베이스가 해석하는 조건이나 명령의 의미를 바꿀 수 있습니다.</p><p>이 페이지에서는 GET 요청으로 전달되는 도서 검색어를 대상으로, 입력값이 조회 결과에 어떤 영향을 미치는지 공용 도서 테이블로 살펴봅니다.</p></article>
      <div class="reading-cards"><article class="panel reading-card"><span class="reading-card-icon">⌕</span><h3>무엇이 노출될 수 있나요?</h3><p>조회 조건이 바뀌면 원래 검색어와 일치하지 않는 데이터까지 응답에 포함될 수 있습니다. 실제 영향은 애플리케이션의 권한과 쿼리 범위에 따라 달라집니다.</p></article><article class="panel reading-card"><span class="reading-card-icon">↗</span><h3>왜 알아야 하나요?</h3><p>입력값이 쿼리 구조에 영향을 주는 방식을 이해하면, 취약한 코드의 위험을 파악하고 안전한 데이터베이스 접근 방법을 선택할 수 있습니다.</p></article></div>
      <div class="reading-callout"><span>학습 범위</span><p>이 실습은 공용 데이터베이스의 도서 테이블을 대상으로 합니다. 사용자 테이블도 교육용 예시 데이터이며, 실습 환경 밖에서 사용하지 마세요.</p></div>
    </section>

    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">02 · ROOT CAUSE</div><h2>사용자 입력을 SQL 코드와 데이터로 구분하지 못하는 것이 원인입니다.</h2><p>서버가 검색어를 SQL 문자열에 직접 이어 붙이면 입력값 안의 따옴표나 조건식이 단순한 데이터가 아니라 SQL 문법으로 해석될 수 있습니다. 이 실습의 취약한 쿼리도 상품명 입력값을 SQL 문장에 직접 결합합니다.</p></article>
      <article class="panel cause-panel"><div class="cause-row"><span class="cause-number">A</span><div><h3>문자열 직접 결합</h3><p>입력값이 쿼리의 일부가 되어 조회 조건을 바꿀 수 있습니다.</p><code>WHERE name = '입력값'</code></div></div><div class="cause-row"><span class="cause-number">B</span><div><h3>입력값 필터링에 의존</h3><p>특정 문자만 차단하는 검증은 우회될 수 있으며, 입력을 SQL 코드로 해석하는 근본 원인을 해결하지 못합니다.</p></div></div></article>
      <div class="reading-callout defense-callout"><span>안전한 처리</span><p>파라미터 바인딩을 사용하면 입력값을 SQL 문법과 분리된 데이터로 전달할 수 있습니다. DB 계정 권한도 필요한 범위로 제한해야 합니다.</p></div>
    </section>

    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>입력값 조작에 따른 도서 조회 결과의 변화를 관찰해 보세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>일반 검색어로 도서를 조회합니다.</p></div><div><span>02</span><p>SQL 조건식을 입력해 결과 차이를 비교합니다.</p></div><div><span>03</span><p>요청 URL과 응답 데이터의 관계를 살펴봅니다.</p></div></div></article>
        <article class="panel exercise-panel"><div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>도서 검색</h2></div><span class="method-pill">GET</span></div><p class="exercise-description">도서명이 URL의 <code>name</code> 파라미터로 전송됩니다.</p><form @submit.prevent="runLab"><label for="search-query">도서명</label><div class="input-row"><input id="search-query" v-model="query" placeholder="예: 싯다르타" autocomplete="off" /><button class="run-button" :class="{ busy: loading }" :disabled="loading" :aria-busy="loading"><span class="run-label run-idle" :aria-hidden="loading">요청 보내기 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!loading">요청 중…</span></button></div><div class="hint-row"><span>💡</span><span><button type="button" class="text-button" @click="query = '싯다르타'">일반 검색</button> 또는 <button type="button" class="text-button" @click="query = &quot;' OR '1'='1' -- &quot;">조건 우회 입력</button>을 선택해 결과를 비교해 보세요.</span></div></form>
          <div class="request-preview"><div class="preview-label">요청 미리보기</div><code><span>GET</span> /api/labs/sqli/get?name={{ encodeQuery(query || '…') }}</code></div>
        </article>
        <div v-if="error" class="alert error-alert">{{ error }}</div>
        <article v-if="result" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading"><div class="response-heading"><div><div class="eyebrow muted">SERVER RESPONSE</div><h2>조회 결과</h2></div><span class="response-status"><i></i> 200 OK</span></div><div class="result-summary">{{ result.rows.length }}권의 도서가 반환되었습니다.<span v-if="result.injection_detected" class="detected">조건 우회 동작 확인</span></div><div class="product-list"><div v-for="item in result.rows" :key="item.id" class="product-row"><span class="product-avatar">{{ item.title.slice(0, 1) }}</span><span class="product-name"><b>{{ item.title }}</b><small>{{ item.author }}</small></span><span class="product-price">₩{{ item.price.toLocaleString() }}</span></div></div><div class="response-explain">{{ result.message }}</div></article>
      </div>
      <aside class="lab-aside"><article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>Injection</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>도서 검색 · books</b></div></article><article class="panel tip-panel"><div class="tip-heading"><span>✦</span> 학습 힌트</div><p>GET 요청은 입력값이 URL에 표시됩니다. 서버가 이 값을 SQL 문장에 안전하지 않게 연결하면 조건식을 바꿀 수 있습니다.</p><div class="tip-divider"></div><small>공용 도서 데이터베이스를 대상으로 합니다.</small></article><div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육 환경에서만 사용하세요.</p></div></aside>
    </div>
  </div>
</template>
