<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import SqliGet from './views/lessons/sqli/SqliGet.vue'

import Traversal from './views/lessons/traversal/Traversal.vue'

import DockerVolume from './views/lessons/docker_volume/DockerVolume.vue'

const volumePath = '/lessons/docker_volume'
const volumePage = computed(() => {
  if (path.value === volumePath) return 'intro'
  return ['intro', 'cause', 'lab'].find(id => path.value === volumePath + '/' + id)
})

import StaticRelease from './views/lessons/static_release/StaticRelease.vue'

const releasePath = '/lessons/static-release'
const isRelease = computed(() => path.value === releasePath)
const lessonPath = '/lessons/traversal'
const isTraversal = computed(() => [lessonPath, lessonPath + '/files', lessonPath + '/directories'].includes(path.value))
const path = ref(window.location.pathname)
const isSqliGet = computed(() => path.value === '/lessons/sqli/get')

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
      <button class="nav-link" :class="{ active: !isSqliGet && !isTraversal && !volumePage && !isRelease }" @click="navigate('/')">
        <span class="nav-icon">⌂</span> 대시보드
      </button>
      <div class="side-caption lesson-caption">취약점 목록 <span class="count">04</span></div>
      <div class="sidebar-vulnerability-tabs" role="tablist" aria-label="취약점 목록">
        <button class="vulnerability-tab" :class="{ active: isSqliGet }" role="tab" :aria-selected="isSqliGet" @click="navigate('/lessons/sqli/get')">
          <span class="nav-icon code-icon">&lt;/&gt;</span>
          <span class="nav-copy"><b>SQL Injection</b><small>GET 방식 · 초급</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" role="tab" :aria-selected="isTraversal" :class="{ active: isTraversal }" @click="navigate(lessonPath)"><span class="nav-icon">⌘</span><span class="nav-copy"><b>Directory Traversal</b><small>경로 처리 / 초급</small></span><span class="chevron">›</span></button>
        <button class="vulnerability-tab" role="tab" :aria-selected="!!volumePage" :class="{active:volumePage}" @click="navigate(volumePath)"><span class="nav-icon">▣</span><span class="nav-copy"><b>Docker 볼륨 백업 노출</b><small>컨테이너 설정 / 초급</small></span><span class="chevron">›</span></button>
        <button class="vulnerability-tab" role="tab" :aria-selected="isRelease" :class="{ active: isRelease }" @click="navigate(releasePath)"><span class="nav-icon">▤</span><span class="nav-copy"><b>정적 파일 오배포</b><small>Docker 배포 / 초급</small></span><span class="chevron">›</span></button>
      </div>
      <div class="sidebar-note"><span class="note-icon">i</span><p>모든 실습은 격리된 로컬 데이터로 진행됩니다.</p></div>
      <div class="sidebar-footer"><span class="online-dot"></span> 실습 환경 준비됨</div>
    </aside>

    <main class="main-area">
      <header class="topbar"><div class="breadcrumb">Vuln Lab <span>/</span> {{ isSqliGet ? 'SQL Injection' : isTraversal ? 'Directory Traversal' : volumePage ? 'Docker 볼륨 백업 노출' : isRelease ? '정적 파일 오배포' : '대시보드' }}</div><div class="top-tag"><span class="online-dot"></span> 로컬 학습 환경</div></header>

      <section v-if="!isSqliGet && !isTraversal && !volumePage && !isRelease" class="content home-content">
        <div class="hero">
          <div class="hero-copy"><div class="eyebrow"><span class="eyebrow-dot"></span> WEB SECURITY TRAINING</div>
            <h1>안전한 실습으로<br />웹 취약점을 배워보세요.</h1>
            <p>Vuln Lab은 웹 보안 취약점의 원리와 영향을 직접 확인하고,<br class="desktop-break" /> 안전한 개발 방법을 학습하기 위한 로컬 실습 환경입니다.</p>
            <button class="primary-button" @click="navigate('/lessons/sqli/get')">실습 시작하기 <span>→</span></button>
          </div>
          <div class="hero-art" aria-hidden="true"><div class="orbit orbit-one"></div><div class="orbit orbit-two"></div><div class="shield"><span>⌑</span><i></i></div><div class="art-chip chip-top">&lt;safe /&gt;</div><div class="art-chip chip-bottom">● isolated lab</div></div>
          <div class="hero-index">01 <span>/ 04</span></div>
        </div>
        <div class="section-heading"><div><div class="eyebrow muted">LEARNING PATH</div><h2>취약점 둘러보기</h2></div><span class="section-count">현재 4개 실습 제공</span></div>
        <div class="lesson-grid">
          <button class="lesson-card" @click="navigate('/lessons/sqli/get')">
            <span class="card-icon">⌘</span><span class="card-body"><span class="card-meta"><span class="badge">입력값 처리</span><span class="difficulty"><i></i> 초급</span></span><strong>GET 방식 SQL Injection</strong><small>검색 입력값이 SQL 쿼리에 전달되는 과정을 확인하고, 취약점이 데이터 조회에 미치는 영향을 실습합니다.</small><span class="card-path">GET <span>/api/labs/sqli/get</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(lessonPath)"><span class="card-icon">⌘</span><span class="card-body"><span class="card-meta"><span class="badge">경로 처리</span><span class="difficulty">초급</span></span><strong>Directory Traversal</strong><small>자료실 경로를 바꿔 폴더 목록과 문서 본문을 확인합니다.</small><span class="card-path">GET <span>/api/labs/traversal</span></span></span><span class="card-arrow">↗</span></button>
          <button class="lesson-card" @click="navigate(volumePath)"><span class="card-icon">▣</span><span class="card-body"><span class="badge">컨테이너 설정</span><strong>Docker 볼륨 백업 노출</strong><small>공개 자료실의 요청을 편집하고 가상 정산 백업의 노출을 확인합니다.</small></span></button>
          <button class="lesson-card" @click="navigate(releasePath)"><span class="card-icon">▤</span><span class="card-body"><span class="badge">Docker 배포</span><strong>정적 파일 오배포</strong><small>버전 1.4 문서의 공개 범위를 조사합니다.</small></span></button>
        </div>
        <div class="purpose"><span class="purpose-icon">✳</span><div><strong>학습 목적</strong><p>허가된 로컬 실습 환경에서만 동작합니다. 공격 기법을 이해하고 입력값 검증과 파라미터 바인딩의 중요성을 익혀보세요.</p></div></div>
      </section>

      <DockerVolume v-else-if="volumePage" :page="volumePage" @navigate="navigate" />
      <StaticRelease v-else-if="isRelease" />
      <Traversal v-else-if="isTraversal" />
      <SqliGet v-else />
    </main>
  </div>
</template>
