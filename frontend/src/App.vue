<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import SqliGet from './views/lessons/sqli/SqliGet.vue'
import IdorGet from './views/lessons/idor/IdorGet.vue' 
import ParamTampering from './views/lessons/param_tampering/ParamTampering.vue'
import XssSearch from './views/lessons/xss/XssSearch.vue'
import SsrfPreview from './views/lessons/ssrf/SsrfPreview.vue'
import HttpInjectionGet from './views/lessons/http_injection/HttpInjectionGet.vue'
import MaliciousFileUpload from './views/lessons/malicious_file_upload/MaliciousFileUpload.vue'
import ArpSpoofing from './views/lessons/arp_spoofing/ArpSpoofing.vue'
import Traversal from './views/lessons/traversal/Traversal.vue'
import DockerVolume from './views/lessons/docker_volume/DockerVolume.vue'
import StaticRelease from './views/lessons/static_release/StaticRelease.vue'
import LabLesson from './views/lessons/lab/LabLesson.vue'
import { loadJson } from './views/lessons/lessonCache.js'

// These two lessons render their page from API data; fetching it up front lets the
// page appear immediately (no blank/loading flash) when it is opened.
for (const url of ['/api/labs/brute_force/content', '/api/labs/mass_assignment/content', '/api/lessons/docker_volume']) loadJson(url).catch(() => {})

const PARAM_TAMPERING_PATH = '/lessons/param_tampering/order'
const XSS_PATH = '/lessons/xss/search'
const SSRF_PATH = '/lessons/ssrf/preview'
const HTTP_INJECTION_PATH = '/lessons/http_injection/get'
const MALICIOUS_FILE_UPLOAD_PATH = '/lessons/malicious_file_upload/upload'
const ARP_SPOOFING_PATH = '/lessons/arp_spoofing/attack'
const lessonPath = '/lessons/traversal'
const volumePath = '/lessons/docker_volume'
const releasePath = '/lessons/static-release'
const BRUTE_FORCE_PATH = '/lessons/brute_force'
const BRUTE_FORCE_TABS = ['intro', 'cause', 'practice']
const MASS_ASSIGNMENT_PATH = '/lessons/mass_assignment'

const lessonGrid = ref(null)
const lessonCount = ref(0)

function updateLessonCount() {
  lessonCount.value =
    lessonGrid.value?.querySelectorAll('.lesson-card').length ?? 0
}
watch(lessonGrid, updateLessonCount, {
  flush: 'post'
})
const path = ref(window.location.pathname)
const isSqliGet = computed(() => path.value === '/lessons/sqli/get')
const isIdorGet = computed(() => path.value === '/lessons/idor/get')
const isParamTampering = computed(() => path.value === PARAM_TAMPERING_PATH)
const isXss = computed(() => path.value === XSS_PATH)
const isSsrf = computed(() => path.value === SSRF_PATH)
const isHttpInjectionGet = computed(() => path.value === HTTP_INJECTION_PATH)
const isMaliciousFileUpload = computed(() => path.value === MALICIOUS_FILE_UPLOAD_PATH)
const isArpSpoofing = computed(() => path.value === ARP_SPOOFING_PATH)
const isTraversal = computed(() => [lessonPath, lessonPath + '/files', lessonPath + '/directories'].includes(path.value))
const volumePage = computed(() => {
  if (path.value === volumePath) return 'intro'
  return ['intro', 'cause', 'lab'].find(id => path.value === volumePath + '/' + id)
})
const isRelease = computed(() => path.value === releasePath)
const bruteForceTab = computed(() => {
  if (path.value === BRUTE_FORCE_PATH) return 'intro'
  return BRUTE_FORCE_TABS.find(id => path.value === BRUTE_FORCE_PATH + '/' + id)
})
const isBruteForce = computed(() => !!bruteForceTab.value)
const massAssignmentTab = computed(() => {
  if (path.value === MASS_ASSIGNMENT_PATH) return 'intro'
  return BRUTE_FORCE_TABS.find(id => path.value === MASS_ASSIGNMENT_PATH + '/' + id)
})
const isMassAssignment = computed(() => !!massAssignmentTab.value)
const isHome = computed(() => !isSqliGet.value && !isIdorGet.value
  && !isParamTampering.value && !isXss.value && !isSsrf.value
  && !isHttpInjectionGet.value && !isMaliciousFileUpload.value && !isArpSpoofing.value
  && !isTraversal.value && !volumePage.value && !isRelease.value
  && !isBruteForce.value && !isMassAssignment.value)
const pageTitle = computed(() => {
  if (isSqliGet.value) return 'SQL Injection'
  if (isIdorGet.value) return 'IDOR'
  if (isParamTampering.value) return 'Parameter Tampering'
  if (isXss.value) return 'Reflected XSS'
  if (isSsrf.value) return 'SSRF'
  if (isHttpInjectionGet.value) return 'HTTP Injection'
  if (isMaliciousFileUpload.value) return 'Malicious File Upload'
  if (isArpSpoofing.value) return 'ARP Spoofing'
  if (isTraversal.value) return 'Directory Traversal'
  if (volumePage.value) return '문서 접근 제어 누락'
  if (isRelease.value) return '정적 파일 오배포'
  if (isBruteForce.value) return 'Brute Force'
  if (isMassAssignment.value) return 'Mass Assignment'
  return '대시보드'
})

// Switching tabs inside a lesson passes { scroll: false } so it behaves like the
// lessons whose tabs are local state (no jump back to the top).
function navigate(nextPath, { scroll = true } = {}) {
  if (nextPath !== path.value) window.history.pushState({}, '', nextPath)
  path.value = nextPath
  if (scroll) window.scrollTo({ top: 0, behavior: 'smooth' })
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
      <button class="nav-link" :class="{ active: isHome }" @click="navigate('/')">
        <span class="nav-icon">⌂</span> 대시보드
      </button>
      <div class="side-caption lesson-caption">취약점 목록 <span class="count">13</span></div>
      <div class="sidebar-vulnerability-tabs" role="tablist" aria-label="취약점 목록">
        <button class="vulnerability-tab" :class="{ active: isSqliGet }" role="tab" :aria-selected="isSqliGet" @click="navigate('/lessons/sqli/get')">
          <span class="nav-icon code-icon">&lt;/&gt;</span>
          <span class="nav-copy"><b>SQL Injection</b><small>GET 방식</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isParamTampering }" role="tab" :aria-selected="isParamTampering" @click="navigate(PARAM_TAMPERING_PATH)">
          <span class="nav-icon code-icon">₩</span>
          <span class="nav-copy"><b>Parameter Tampering</b><small>가격 조작</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isXss }" role="tab" :aria-selected="isXss" @click="navigate(XSS_PATH)">
          <span class="nav-icon code-icon">&lt;!&gt;</span>
          <span class="nav-copy"><b>Reflected XSS</b><small>검색</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isSsrf }" role="tab" :aria-selected="isSsrf" @click="navigate(SSRF_PATH)">
          <span class="nav-icon code-icon">⇢</span>
          <span class="nav-copy"><b>SSRF</b><small>링크 미리보기</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isHttpInjectionGet }" role="tab" :aria-selected="isHttpInjectionGet" @click="navigate(HTTP_INJECTION_PATH)">
          <span class="nav-icon code-icon">H</span>
          <span class="nav-copy"><b>HTML Injection</b><small>Reflected URL</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isMaliciousFileUpload }" role="tab" :aria-selected="isMaliciousFileUpload" @click="navigate(MALICIOUS_FILE_UPLOAD_PATH)">
          <span class="nav-icon code-icon">↑</span>
          <span class="nav-copy"><b>Malicious File Upload</b><small>POST 방식</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isArpSpoofing }" role="tab" :aria-selected="isArpSpoofing" @click="navigate(ARP_SPOOFING_PATH)">
          <span class="nav-icon code-icon">⇄</span>
          <span class="nav-copy"><b>ARP Spoofing</b><small>MITM · L2</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isTraversal }" role="tab" :aria-selected="isTraversal" @click="navigate(lessonPath)">
          <span class="nav-icon code-icon">⌘</span>
          <span class="nav-copy"><b>Directory Traversal</b><small>경로 처리</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: !!volumePage }" role="tab" :aria-selected="!!volumePage" @click="navigate(volumePath)">
          <span class="nav-icon code-icon">▣</span>
          <span class="nav-copy"><b>문서 접근 제어 누락</b><small>접근 제어 누락</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isRelease }" role="tab" :aria-selected="isRelease" @click="navigate(releasePath)">
          <span class="nav-icon code-icon">▤</span>
          <span class="nav-copy"><b>정적 파일 오배포</b><small>Docker 배포</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isBruteForce }" role="tab" :aria-selected="isBruteForce" @click="navigate(BRUTE_FORCE_PATH + '/intro')">
          <span class="nav-icon code-icon">***</span>
          <span class="nav-copy"><b>Brute Force</b><small>무차별 대입</small></span>
          <span class="chevron">›</span>
        </button>
        <button class="vulnerability-tab" :class="{ active: isMassAssignment }" role="tab" :aria-selected="isMassAssignment" @click="navigate(MASS_ASSIGNMENT_PATH + '/intro')">
          <span class="nav-icon code-icon">{…}</span>
          <span class="nav-copy"><b>Mass Assignment</b><small>대량 할당</small></span>
          <span class="chevron">›</span>
        </button><button class="vulnerability-tab"
  :class="{ active: isIdorGet }"
  role="tab"
  @click="navigate('/lessons/idor/get')">
  <span class="nav-icon code-icon">ID</span>
  <span class="nav-copy">
  <b>IDOR</b>
  <small>직접 객체 참조</small>
</span>
  <span class="chevron">›</span>
</button>
      </div>
      <div class="sidebar-note"><span class="note-icon">i</span><p>모든 실습은 격리된 로컬 데이터로 진행됩니다.</p></div>
      <div class="sidebar-footer"><span class="online-dot"></span> 실습 환경 준비됨</div>
    </aside>

    <main class="main-area">
      <header class="topbar"><div class="breadcrumb">Vuln Lab <span>/</span> {{ pageTitle }}</div><div class="top-tag"><span class="online-dot"></span> 로컬 학습 환경</div></header>

      <section v-if="isHome" class="content home-content">
        <div class="hero">
          <div class="hero-copy"><div class="eyebrow"><span class="eyebrow-dot"></span> WEB SECURITY TRAINING</div>
            <h1>안전한 실습으로<br />웹 취약점을 배워보세요.</h1>
            <p>Vuln Lab은 웹 보안 취약점의 원리와 영향을 직접 확인하고,<br class="desktop-break" /> 안전한 개발 방법을 학습하기 위한 로컬 실습 환경입니다.</p>
            <button class="primary-button" @click="navigate('/lessons/sqli/get')">실습 시작하기 <span>→</span></button>
          </div>
          <div class="hero-art" aria-hidden="true"><div class="orbit orbit-one"></div><div class="orbit orbit-two"></div><div class="shield"><span>⌑</span><i></i></div><div class="art-chip chip-top">&lt;safe /&gt;</div><div class="art-chip chip-bottom">● isolated lab</div></div>

        </div>
        <div class="section-heading"><div><div class="eyebrow muted">LEARNING PATH</div><h2>취약점 둘러보기</h2></div><span class="section-count">현재 {{ lessonCount }}개 실습 제공</span></div>
        <div class="lesson-grid" ref="lessonGrid">
          <button class="lesson-card" @click="navigate('/lessons/sqli/get')">
            <span class="card-icon">⌘</span><span class="card-body"><span class="card-meta"><span class="badge">입력값 처리</span></span><strong>SQL Injection</strong><small>검색 입력값이 SQL 쿼리에 전달되는 과정을 확인하고, 취약점이 데이터 조회에 미치는 영향을 실습합니다.</small><span class="card-path">GET <span>/api/lessons/sqli/get</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(PARAM_TAMPERING_PATH)">
            <span class="card-icon">₩</span><span class="card-body"><span class="card-meta"><span class="badge">비즈니스 로직</span></span><strong>파라미터 변조 · 가격 조작</strong><small>주문 요청 본문의 가격 값을 바꿔, 서버가 클라이언트 값을 그대로 믿을 때 결제 금액이 어떻게 조작되는지 실습합니다.</small><span class="card-path">POST <span>/api/lessons/param_tampering/order</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(XSS_PATH)">
            <span class="card-icon">&lt;!&gt;</span><span class="card-body"><span class="card-meta"><span class="badge">출력값 처리</span></span><strong>반사형 XSS · 검색 결과</strong><small>검색어가 이스케이프 없이 결과 메시지에 출력될 때, 입력한 HTML과 스크립트가 브라우저에서 코드로 실행되는 과정을 실습합니다.</small><span class="card-path">GET <span>/api/lessons/xss/search</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(SSRF_PATH)">
            <span class="card-icon">⇢</span><span class="card-body"><span class="card-meta"><span class="badge">서버 요청 처리</span></span><strong>SSRF · 링크 미리보기</strong><small>링크 미리보기 기능에서 서버가 사용자가 준 주소로 요청을 보낼 때, 외부에서 닿을 수 없는 내부 서비스까지 접근되는 과정을 실습합니다.</small><span class="card-path">POST <span>/api/lessons/ssrf/preview</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(HTTP_INJECTION_PATH)">
            <span class="card-icon">H</span><span class="card-body"><span class="card-meta"><span class="badge">HTML 반사 출력</span></span><strong>HTML Injection - Reflected (URL)</strong><small>현재 URL을 그대로 출력하는 페이지에서 요청 패킷을 가로채 수정하고, 응답 HTML에 마크업이 삽입되는 결과를 확인합니다.</small><span class="card-path">GET <span>/htmli_current_url.php</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(MALICIOUS_FILE_UPLOAD_PATH)">
            <span class="card-icon">↑</span><span class="card-body"><span class="card-meta"><span class="badge">파일 업로드</span></span><strong>악성 파일 업로드</strong><small>파일 검증이 부족한 업로드 기능의 위험을 저장·실행 없는 시뮬레이션으로 확인합니다.</small><span class="card-path">POST <span>/api/lessons/malicious_file_upload/upload</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(ARP_SPOOFING_PATH)">
            <span class="card-icon">⇄</span><span class="card-body"><span class="card-meta"><span class="badge">네트워크 · MITM</span></span><strong>ARP Spoofing</strong><small>같은 LAN에서 ARP의 인증 부재를 악용해 피해자와 서버 사이의 중간자가 되어 트래픽을 가로채고 변조하는 과정을 실습합니다.</small><span class="card-path">POST <span>/api/lessons/arp_spoofing/attack</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(lessonPath)"><span class="card-icon">⌘</span><span class="card-body"><span class="card-meta"><span class="badge">경로 처리</span></span><strong>Directory Traversal</strong><small>자료실 경로를 바꿔 폴더 목록과 문서 본문을 확인합니다.</small><span class="card-path">GET <span>/api/labs/traversal</span></span></span><span class="card-arrow">↗</span></button>
          <button class="lesson-card" @click="navigate(volumePath)"><span class="card-icon">▣</span><span class="card-body"><span class="badge">접근 제어 누락</span><strong>문서 접근 제어 누락</strong><small>Docker Volume 기반 자료실의 검색 및 상세 응답에서 문서별 열람 권한 누락을 확인합니다.</small></span></button>
          <button class="lesson-card" @click="navigate(releasePath)"><span class="card-icon">▤</span><span class="card-body"><span class="badge">Docker 배포</span><strong>정적 파일 오배포</strong><small>버전 1.4 문서의 공개 범위를 조사합니다.</small></span></button>
          <button class="lesson-card" @click="navigate(BRUTE_FORCE_PATH + '/intro')">
            <span class="card-icon">⋯</span><span class="card-body"><span class="card-meta"><span class="badge">인증</span></span><strong>Brute Force</strong><small>로그인 시도 횟수를 서버가 제한하지 않을 때의 위험을 가상 계정으로 관찰합니다.</small><span class="card-path">POST <span>/api/labs/brute_force/login</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate(MASS_ASSIGNMENT_PATH + '/intro')">
            <span class="card-icon">{…}</span><span class="card-body"><span class="card-meta"><span class="badge">접근 제어</span></span><strong>Mass Assignment</strong><small>회원가입 요청에 폼에 없는 필드를 더했을 때, 서버가 그 값을 저장해 권한이 바뀌는 과정을 가상 계정으로 실습합니다.</small><span class="card-path">POST <span>/api/labs/mass_assignment/bind_all/signup</span></span></span><span class="card-arrow">↗</span>
          </button>
          <button class="lesson-card" @click="navigate('/lessons/idor/get')">
  <span class="card-icon">ID</span>
  <span class="card-body">
    <span class="card-meta">
      <span class="badge">접근 제어</span>
    </span>
    <strong>IDOR</strong>
    <small>객체별 접근 권한 검증의 중요성을 확인합니다.</small>
  </span>
  <span class="card-arrow">↗</span>
</button>
        </div>
      </section>

      <SqliGet v-else-if="isSqliGet" />
      <IdorGet v-else-if="isIdorGet" />
      <ParamTampering v-else-if="isParamTampering" />
      <XssSearch v-else-if="isXss" />
      <SsrfPreview v-else-if="isSsrf" />
      <HttpInjectionGet v-else-if="isHttpInjectionGet" />
      <MaliciousFileUpload v-else-if="isMaliciousFileUpload" />
      <ArpSpoofing v-else-if="isArpSpoofing" />
      <Traversal v-else-if="isTraversal" />
      <DockerVolume v-else-if="volumePage" :page="volumePage" @navigate="navigate" />
      <StaticRelease v-else-if="isRelease" />
      <LabLesson v-else-if="isBruteForce" :key="'brute_force'" slug="brute_force" :tab="bruteForceTab" :navigate="navigate" />
      <LabLesson v-else-if="isMassAssignment" :key="'mass_assignment'" slug="mass_assignment" :tab="massAssignmentTab" :navigate="navigate" />
    </main>
  </div>
</template>
<style scoped>
.home-content .lesson-card .card-path {
  display: none !important;
}

.home-content .lesson-card .card-body,
.home-content .lesson-card .card-meta {
  border-bottom: none !important;
}
</style>