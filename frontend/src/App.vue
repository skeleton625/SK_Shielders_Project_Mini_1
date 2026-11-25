<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import SqliGet from './views/lessons/sqli/SqliGet.vue'
import IdorGet from './views/lessons/idor/IdorGet.vue'

const path = ref(window.location.pathname)
const isSqliGet = computed(() => path.value === '/lessons/sqli/get')
const isIdorGet = computed(() => path.value === '/lessons/idor/get')
function navigate(nextPath) {
  window.history.pushState({}, '', nextPath)
  path.value = nextPath
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
function syncPath() { path.value = window.location.pathname }

onMounted(() => window.addEventListener('popstate', syncPath))
onUnmounted(() => window.removeEventListener('popstate', syncPath))
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <button class="brand" @click="navigate('/')" aria-label="홈으로 이동">
        <span class="brand-mark">V</span><span>VULN<span class="brand-light">LAB</span></span>
      </button>
      <div class="side-caption">학습 메뉴</div>
      <button class="nav-link" :class="{ active: !isSqliGet && !isIdorGet }" @click="navigate('/')">
        <span class="nav-icon">⌂</span> 대시보드
      </button>
      <div class="side-caption lesson-caption">취약점 목록 <span class="count">02</span></div>
      <div class="sidebar-vulnerability-tabs" role="tablist" aria-label="취약점 목록">
        <button class="vulnerability-tab" :class="{ active: isSqliGet }" role="tab" :aria-selected="isSqliGet" @click="navigate('/lessons/sqli/get')">
          <span class="nav-icon code-icon">&lt;/&gt;</span>
          <span class="nav-copy"><b>SQL Injection</b><small>GET 방식 · 초급</small></span>
          <span class="chevron">›</span>
        </button><button class="vulnerability-tab"
  :class="{ active: isIdorGet }"
  role="tab"
  @click="navigate('/lessons/idor/get')">
  <span class="nav-icon code-icon">ID</span>
  <span class="nav-copy">
    <b>IDOR</b>
    <small>GET 방식 · 초급</small>
  </span>
  <span class="chevron">›</span>
</button>
      </div>
      <div class="sidebar-note"><span class="note-icon">i</span><p>모든 실습은 격리된 로컬 데이터로 진행됩니다.</p></div>
      <div class="sidebar-footer"><span class="online-dot"></span> 실습 환경 준비됨</div>
    </aside>

    <main class="main-area">
      <header class="topbar"><div class="breadcrumb">Vuln Lab <span>/</span> {{ isSqliGet ? 'SQL Injection' : '대시보드' }}</div><div class="top-tag"><span class="online-dot"></span> 로컬 학습 환경</div></header>

      <section v-if="!isSqliGet && !isIdorGet" class="content home-content">
        <div class="hero">
          <div class="hero-copy"><div class="eyebrow"><span class="eyebrow-dot"></span> WEB SECURITY TRAINING</div>
            <h1>안전한 실습으로<br />웹 취약점을 배워보세요.</h1>
            <p>Vuln Lab은 웹 보안 취약점의 원리와 영향을 직접 확인하고,<br class="desktop-break" /> 안전한 개발 방법을 학습하기 위한 로컬 실습 환경입니다.</p>
            <button class="primary-button" @click="navigate('/lessons/sqli/get')">실습 시작하기 <span>→</span></button>
          </div>
          <div class="hero-art" aria-hidden="true"><div class="orbit orbit-one"></div><div class="orbit orbit-two"></div><div class="shield"><span>⌑</span><i></i></div><div class="art-chip chip-top">&lt;safe /&gt;</div><div class="art-chip chip-bottom">● isolated lab</div></div>
          <div class="hero-index">01 <span>/ 01</span></div>
        </div>
        <div class="section-heading"><div><div class="eyebrow muted">LEARNING PATH</div><h2>취약점 둘러보기</h2></div><span class="section-count">현재 1개 실습 제공</span></div>
        <div class="lesson-grid">
          <button class="lesson-card" @click="navigate('/lessons/sqli/get')">
            <span class="card-icon">⌘</span><span class="card-body"><span class="card-meta"><span class="badge">입력값 처리</span><span class="difficulty"><i></i> 초급</span></span><strong>GET 방식 SQL Injection</strong><small>검색 입력값이 SQL 쿼리에 전달되는 과정을 확인하고, 취약점이 데이터 조회에 미치는 영향을 실습합니다.</small><span class="card-path">GET <span>/api/labs/sqli/get</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate('/lessons/idor/get')">
  <span class="card-icon">ID</span>
  <span class="card-body">
    <b>IDOR</b>
    <small>GET 방식 · 초급</small>
  </span>
</button>
        </div>
        <div class="purpose"><span class="purpose-icon">✳</span><div><strong>학습 목적</strong><p>허가된 로컬 실습 환경에서만 동작합니다. 공격 기법을 이해하고 입력값 검증과 파라미터 바인딩의 중요성을 익혀보세요.</p></div></div>
      </section>

      <SqliGet v-else-if="isSqliGet" />
      <IdorGet v-else-if="isIdorGet" />
    </main>
  </div>
</template>
