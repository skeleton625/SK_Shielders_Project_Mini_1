<script setup>
import { computed, onMounted, ref } from 'vue'
// 패널·탭 등 실습 페이지 공통 레이아웃은 SQLi 화면의 스타일을 재사용한다.
import '../sqli/sqli.css'
import '../lab-common.css'
import './ssrf.css'

const API = '/api/lessons/ssrf'

const activeSection = ref('intro')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

// ── 입력 도우미: 대상 → 경로 (→ 주소 표기)를 골라 URL을 조립한다 ─────────────────
const TARGETS = [
  { id: 'news', label: '외부 뉴스', host: 'news.example', paths: ['/article/1'], desc: '평범한 외부 사이트입니다. 링크 미리보기가 정상적으로 어떻게 동작하는지 먼저 확인합니다.' },
  { id: 'admin', label: '내부 관리자', host: 'internal-admin', paths: ['/', '/users', '/config'], desc: 'internal-admin은 사내망에서만 열리는 관리자 콘솔입니다. 여러분의 브라우저로는 접속할 수 없지만, 내부망 안에 있는 서버는 접속할 수 있습니다.' },
  { id: 'local', label: '서버 자신', host: 'localhost', paths: ['/', '/admin'], hosts: ['localhost', '127.0.0.1', '2130706433'], desc: 'localhost(127.0.0.1)는 요청을 보내는 컴퓨터 자기 자신입니다. 서버가 요청하면 서버 자신의 내부 전용 페이지를 가리킵니다.' },
  { id: 'meta', label: '클라우드 메타데이터', host: '169.254.169.254', paths: ['/latest/meta-data/', '/latest/meta-data/iam/security-credentials/', '/latest/meta-data/iam/security-credentials/lab-web-role'], desc: '169.254.169.254는 클라우드 서버가 자기 설정과 임시 인증 키를 조회하는 특수 주소입니다. 이 실습에서는 가짜 값만 돌려줍니다.' },
]
const HOST_NOTES = {
  localhost: '이름으로 쓴 서버 자신의 주소입니다.',
  '127.0.0.1': '서버 자신을 가리키는 IP 주소(루프백)입니다.',
  '2130706433': '127.0.0.1을 하나의 10진수로 쓴 표기입니다. "localhost", "127.0.0.1" 문자열만 막는 필터는 이 표기를 막지 못합니다.',
}

const targetId = ref('news')
const pathIndex = ref(0)
const hostAlias = ref('localhost')
const url = ref('http://news.example/article/1')

const target = computed(() => TARGETS.find((t) => t.id === targetId.value))
const pieces = computed(() => {
  const list = [target.value.desc]
  if (target.value.hosts) list.push(HOST_NOTES[hostAlias.value])
  return list
})

function compose() {
  const host = target.value.hosts ? hostAlias.value : target.value.host
  return `http://${host}${target.value.paths[pathIndex.value]}`
}
function pickTarget(id) {
  targetId.value = id
  pathIndex.value = 0
  hostAlias.value = 'localhost'
  url.value = compose()
}
function pickPath(i) {
  pathIndex.value = i
  url.value = compose()
}
function pickHost(h) {
  hostAlias.value = h
  url.value = compose()
}

// ── 요청과 결과 ───────────────────────────────────────────────────────
const loading = ref(false)
const error = ref('')
const result = ref(null) // 화면에 보이는 결과 (취약한 서버 또는 안전한 서버)
const progress = ref(null)

const requestBody = computed(() => JSON.stringify({ url: url.value }))

async function readJson(response) {
  try { return await response.json() } catch { return null }
}

async function post(path, value) {
  const body = await readJson(await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: value }),
  }))
  if (!body) throw new Error('서버 응답을 해석하지 못했습니다.')
  if (body.progress) progress.value = body.progress
  return body
}

async function sendPreview() {
  loading.value = true
  error.value = ''
  try {
    result.value = await post(`${API}/preview`, url.value)
    vulnerableZone.value = result.value.data?.request?.zone || null
  } catch (err) {
    error.value = `${err.message} 백엔드와 실습용 내부 서비스(ssrf_internal) 실행 상태를 확인해 주세요.`
  } finally {
    loading.value = false
  }
}

// 같은 URL을 안전한 서버로 보냈다면 어떻게 되는지 보여 준다 (진행 상태에는 반영하지 않음).
async function openSecure() {
  loading.value = true
  error.value = ''
  try {
    result.value = await post(`${API}/secure/preview`, result.value.data.url)
  } catch (err) {
    error.value = `${err.message} 백엔드 실행 상태를 확인해 주세요.`
  } finally {
    loading.value = false
  }
}

const data = computed(() => (result.value?.ok ? result.value.data : null))
const isSecure = computed(() => data.value?.server === 'secure')
const zone = computed(() => data.value?.request?.zone || null)
const blocked = computed(() => !!data.value?.fetch_error)

const ZONE_LABELS = { public: '외부 인터넷', internal: '내부망', loopback: '서버 자신', metadata: '클라우드 메타데이터' }
const evaluation = computed(() => result.value?.evaluation || null)

// 같은 링크를 공격자 브라우저로 직접 열었다면 어떻게 되는지 (실제 요청 없이 설명만 보여 준다).
const DIRECT_OPEN = {
  internal: 'internal-admin 은 회사 내부망에만 있는 이름이라 외부에서는 찾을 수 없습니다.',
  loopback: '공격자 브라우저에서 localhost는 공격자 자신의 컴퓨터입니다. 회사 서버의 페이지가 열리지 않습니다.',
  metadata: '169.254.169.254는 클라우드 서버 안에서만 응답하는 주소라 외부에서는 닿지 않습니다.',
}
// 안전한 서버는 연결 전에 차단해 구역 정보가 없으므로, 같은 URL을 보낸 취약한 서버 결과의 구역을 쓴다.
const vulnerableZone = ref(null)
const directOpen = computed(() => {
  const z = zone.value || (isSecure.value ? vulnerableZone.value : null)
  if (!z) return null
  if (z === 'public') return { ok: true, text: '외부 사이트라 누구나 열 수 있습니다. 미리보기도 같은 내용을 보여 줍니다.' }
  return { ok: false, text: DIRECT_OPEN[z] }
})

const requestLine = computed(() => {
  const req = data.value?.request
  if (!req) return ''
  return `GET ${req.path} HTTP/1.1\nHost: ${req.host}${req.port && req.port !== 80 ? `:${req.port}` : ''}\nUser-Agent: VulnLab-LinkPreview/1.0`
})

const previewExplain = computed(() => {
  if (!data.value) return ''
  if (isSecure.value && blocked.value) return '안전한 서버는 요청을 보내기 전에 목적지를 확인했습니다. 허용 목록에 없는 주소라 내부망으로는 아무 요청도 나가지 않았습니다.'
  if (blocked.value && !zone.value) return '이 주소는 실습 범위 밖이라 서버가 요청을 보내지 않았습니다. 실제 서비스였다면 서버가 닿을 수 있는 모든 곳이 대상이 됩니다.'
  if (blocked.value) return `서버가 ${ZONE_LABELS[zone.value]}(${data.value.request.ip})까지 연결을 시도했습니다. ${data.value.fetch_error.message}`
  if (zone.value === 'public') return '서버가 외부 뉴스 사이트에 접속해 미리보기를 만들었습니다. 이것이 이 기능의 정상 동작입니다.'
  return '공격자는 이 주소를 직접 열 수 없지만, 내부망 안에 있는 서버가 대신 접속해 내용을 가져다주었습니다. 카드에 보이는 내용은 원래 외부에 보여서는 안 되는 내부 정보입니다.'
})

async function loadProgress() {
  try {
    const body = await readJson(await fetch(`${API}/progress`))
    if (body?.ok) progress.value = body.data.progress
  } catch {
    // 진행 상태는 첫 요청 때 다시 받아온다.
  }
}

onMounted(loadProgress)
</script>

<template>
  <div class="content lab-content lab-page">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> SSRF</div><h1>서버 사이드 요청 위조 (SSRF)</h1><p>링크 미리보기 기능에서 서버가 사용자가 준 주소로 요청을 보낼 때, 내부 전용 서비스까지 접근되는 과정을 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="item in sections" :key="item.id" class="lesson-tab" :class="{ selected: activeSection === item.id }" @click="activeSection = item.id">
        <span>{{ item.number }}</span>{{ item.label }}
      </button>
    </nav>

    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">01 · OVERVIEW</div><h2>서버 사이드 요청 위조(SSRF)란?</h2><p>SSRF(Server-Side Request Forgery)는 서버가 사용자가 넘겨준 URL로 대신 요청을 보내는 기능을 악용해, <strong>공격자가 원하는 곳으로 서버가 요청을 보내게 만드는 취약점</strong>입니다.<br />요청을 보내는 주체가 공격자의 브라우저가 아니라 서버이기 때문에 서버 측 요청 위조라고 부릅니다.</p><p>회사 내부망의 서비스는 보통 방화벽 뒤에 있어 외부에서는 접근할 수 없습니다.<br />하지만 웹 서버는 그 내부망 안에 있으므로 내부 서비스에 자유롭게 요청할 수 있습니다.<br />서버가 목적지를 확인하지 않고 요청하면, 공격자는 <strong>서버를 징검다리 삼아</strong> 외부에서 닿을 수 없는 내부 서비스에 접근합니다.</p><p>이 실습에서는 게시글의 링크 미리보기 기능을 이용해, 서버가 내부 전용 서비스의 내용을 가져와 화면에 보여 주는 과정을 확인합니다.<br />실습의 내부 서비스는 다른 기능과 분리된 전용 컨테이너의 가상 서비스입니다. 실습 환경 밖에서는 사용하지 마세요.</p></article>

      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>PROCESS</span><h3>공격 진행 과정</h3></div>
        <div class="cause-row"><span class="cause-number">1</span><div><h3>서버가 대신 요청하는 기능 찾기</h3><p>URL 미리보기, 이미지 URL로 프로필 사진 등록, 웹훅 주소 등록, 웹 페이지를 PDF로 변환하기처럼 <strong>사용자가 준 주소로 서버가 요청을 보내는 기능</strong>을 찾습니다.<br />정상 주소를 넣어 보고, 서버가 실제로 그 주소에 접속해 내용을 가져오는지 확인합니다.</p><code>POST /preview  {"url": "https://news.example/article/1"}</code></div></div>
        <div class="cause-row"><span class="cause-number">2</span><div><h3>목적지를 내부 주소로 바꾸기</h3><p>URL을 서버 자신이나 내부망의 주소로 바꿉니다.<br />외부에서는 막혀 있는 주소라도 <strong>서버 입장에서는 같은 네트워크 안이라 연결됩니다</strong>.</p><code>http://localhost/admin   http://10.0.0.5:8080/   http://169.254.169.254/latest/meta-data/</code></div></div>
        <div class="cause-row"><span class="cause-number">3</span><div><h3>서버가 내부망에 요청</h3><p>서버는 받은 주소가 어디인지 확인하지 않고 요청을 보냅니다.<br />내부 서비스는 "내부에서 온 요청이니 믿을 만하다"고 보고 <strong>인증 없이 응답합니다</strong>.</p><code>웹 서버 → GET http://internal-admin/   (출발지: 내부망)</code></div></div>
        <div class="cause-row"><span class="cause-number">4</span><div><h3>내부 응답이 공격자에게 전달</h3><p>서버는 받은 응답을 미리보기 결과로 그대로 돌려줍니다.<br />공격자는 <strong>볼 수 없어야 할 관리자 페이지, 내부 API 결과, 클라우드 인증 키</strong>를 자기 화면에서 확인합니다.</p><code>미리보기 결과: "내부 관리자 콘솔 · 운영 설정"</code></div></div>
      </article>

      <div class="reading-cards"><article class="panel reading-card"><span class="reading-card-icon">⚠</span><h3>어떤 피해가 생기나요?</h3><p><b>내부 서비스 노출:</b> 인증 없이 열려 있는 관리자 페이지, 내부 API, 모니터링 도구의 내용을 외부에서 읽습니다.<br /><b>클라우드 키 탈취:</b> 메타데이터 서버(169.254.169.254)에서 서버에 부여된 임시 인증 키를 읽어 클라우드 자원에 접근합니다.<br /><b>내부망 정찰:</b> 응답 시간과 오류 메시지 차이로 내부 IP와 열린 포트를 알아냅니다.<br /><b>추가 공격의 발판:</b> 외부에 공개되지 않은 내부 서비스의 다른 취약점을 서버를 통해 공격합니다.</p></article><article class="panel reading-card"><span class="reading-card-icon">⌕</span><h3>실제 사례</h3><p><b>Capital One (2019):</b> 웹 방화벽의 SSRF로 AWS 메타데이터 서버에서 임시 인증 키를 얻어, 약 1억 명의 고객 정보가 유출되었습니다. 키에 부여된 과도한 권한이 겹쳐 피해가 커졌고, 이후 AWS는 토큰이 있어야 메타데이터를 읽을 수 있는 IMDSv2를 도입했습니다.<br /><b>Microsoft Exchange ProxyLogon (2021):</b> SSRF로 인증을 우회한 뒤 다른 취약점과 엮어 서버에서 원격 코드를 실행했고, 전 세계 수만 개 메일 서버가 공격받았습니다.<br /><b>GitLab (2021):</b> CI 설정 검사 API에 인증 없이 쓸 수 있는 SSRF가 있어, 외부에서 GitLab 서버를 거쳐 내부망에 요청을 보낼 수 있었습니다.</p></article></div>
    </section>

    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">02 · ROOT CAUSE</div><h2>서버가 사용자가 준 URL의 목적지를 확인하지 않고 요청을 보내는 것이 원인입니다.</h2><p>이 실습의 미리보기 API는 요청 본문의 url 값을 받아 그 주소로 바로 요청을 보냅니다.<br />주소가 외부 사이트인지, 서버 자신이나 내부망인지 확인하지 않고, 받은 응답을 그대로 미리보기 결과로 돌려줍니다.</p><p>문제는 <strong>요청을 보내는 주체가 서버라는 점</strong>입니다.<br />같은 주소라도 사용자의 브라우저가 요청하면 막히지만, <strong>내부망 안에 있는 서버가 요청하면 통과합니다</strong>.</p></article>

      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row"><span class="cause-number">A</span><div><h3>목적지 검증 없음</h3><p>사용자가 준 URL을 그대로 요청에 사용합니다.<br />스킴(http, file 등), 호스트, 포트 중 어느 것도 확인하지 않으면 <strong>서버가 닿을 수 있는 모든 곳이 공격 대상</strong>이 됩니다.</p><code>urlopen(payload["url"])</code></div></div>
        <div class="cause-row"><span class="cause-number">B</span><div><h3>내부망을 믿는 내부 서비스</h3><p>내부 서비스가 "내부에서 온 요청은 안전하다"고 보고 인증을 두지 않습니다.<br />서버가 대신 요청하면 <strong>외부 공격자도 내부 사용자와 똑같이 취급됩니다</strong>.</p><code>내부 관리자 페이지: 로그인 없음 · 내부망 IP면 허용</code></div></div>
        <div class="cause-row"><span class="cause-number">C</span><div><h3>우회하기 쉬운 필터와 리다이렉트</h3><p>localhost, 127.0.0.1 같은 문자열만 막는 필터는 <strong>같은 주소의 다른 표기나 내부 호스트 이름으로 우회됩니다</strong>.<br />처음 주소만 검사하고 리다이렉트를 따라가면, 검사를 통과한 외부 주소가 서버를 내부 주소로 다시 보냅니다.</p><code>127.0.0.1 = 2130706433 = 0x7f000001   ·   외부 주소 → 302 → http://localhost/</code></div></div>
      </article>

      <article class="panel flow-panel">
        <div class="lesson-block-title"><span>ATTACK</span><h3>공격 방법 (내부 서비스 접근)</h3></div>
        <div class="flow-step"><span>1</span><div><b>링크 붙여넣기</b><p>사용자가 게시글에 링크를 붙여넣고 미리보기를 누르면, 링크 주소가 url 값으로 서버에 전송됩니다.</p><code>POST /api/lessons/ssrf/preview  {"url": "http://internal-admin/"}</code></div><i>↓</i></div>
        <div class="flow-step"><span>2</span><div><b>서버가 그대로 요청</b><p>서버는 url의 <strong>목적지를 확인하지 않고 바로 요청을 보냅니다</strong>.</p><code>urlopen(url)</code></div><i>↓</i></div>
        <div class="flow-step"><span>3</span><div><b>내부 서비스가 응답</b><p>내부 전용 서비스는 내부망에서 온 요청을 믿고, 인증 없이 관리자 화면을 돌려줍니다.</p><code>200 OK  &lt;title&gt;내부 관리자 콘솔&lt;/title&gt;</code></div><i>↓</i></div>
        <div class="flow-step"><span>4</span><div><b>응답을 그대로 전달</b><p>서버가 내부 응답으로 미리보기 카드를 만들어 사용자 화면에 보여 줍니다. <strong>외부에서는 볼 수 없던 내부 정보가 공격자에게 노출됩니다</strong>.</p></div></div>
      </article>
    </section>

    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel scenario-panel"><div class="panel-title"><span class="panel-icon target-icon">▤</span><div><h2>시나리오</h2><p>커뮤니티 게시판에는 링크를 붙여넣으면 서버가 그 페이지를 대신 열어 제목과 설명을 카드로 보여 주는 미리보기 기능이 있습니다.</p></div></div><p class="scenario-text">이 서버는 사내망 안에 있어서, 외부에서는 열리지 않는 내부 관리자 콘솔(internal-admin)에도 접속할 수 있습니다.<br />외부 사용자인 공격자는 내부 콘솔을 직접 열 수 없지만, 미리보기 링크에 내부 주소를 넣으면 서버가 대신 요청을 보냅니다.<br />서버가 목적지를 확인하지 않는다면, 내부 콘솔의 화면과 그 안에 보관된 관리 API 키가 미리보기 카드로 돌아옵니다.</p></article>

        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>여러분은 공격자입니다. 링크 미리보기 기능으로 서버를 대신 움직여, 외부에서는 열 수 없는 내부 관리자 콘솔에서 관리 API 키를 빼내 보세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>외부 뉴스 링크로 미리보기가 정상적으로 어떻게 동작하는지 확인합니다.</p></div><div><span>02</span><p>링크 주소를 서버만 닿을 수 있는 내부 주소로 바꿔 내부 화면을 엽니다.</p></div><div><span>03</span><p>응답에 보이는 경로를 따라가 관리 API 키를 찾아냅니다.</p></div></div></article>

        <article class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>링크 미리보기</h2></div><span class="method-pill">POST</span></div>
          <p class="exercise-description">게시글에 링크를 붙여넣으면 서버가 그 주소에 접속해 제목과 설명을 가져와 링크 카드를 만듭니다. 서버가 요청할 주소를 조립해 보내 보세요.</p>

          <details class="ssrf-builder">
            <summary class="ssrf-builder-head"><b>입력 도우미</b><small>설명과 입력 조각 보기 · 선택한 조각은 URL에 반영됩니다.</small><span class="ssrf-builder-toggle" aria-hidden="true"></span></summary>
            <div class="ssrf-builder-row"><span>① 대상</span><div class="ssrf-chips"><button v-for="t in TARGETS" :key="t.id" type="button" class="ssrf-chip" :class="{ selected: targetId === t.id }" @click="pickTarget(t.id)">{{ t.label }}</button></div></div>
            <div v-if="target.hosts" class="ssrf-builder-row"><span>② 주소 표기</span><div class="ssrf-chips"><button v-for="h in target.hosts" :key="h" type="button" class="ssrf-chip" :class="{ selected: hostAlias === h }" @click="pickHost(h)">{{ h }}</button></div></div>
            <div class="ssrf-builder-row"><span>{{ target.hosts ? '③' : '②' }} 경로</span><div class="ssrf-chips"><button v-for="(p, i) in target.paths" :key="p" type="button" class="ssrf-chip" :class="{ selected: pathIndex === i }" @click="pickPath(i)">{{ p }}</button></div></div>
            <ul class="ssrf-pieces"><li v-for="piece in pieces" :key="piece">{{ piece }}</li></ul>
          </details>

          <form @submit.prevent="sendPreview">
            <label for="ssrf-url">링크 주소 (url) <small class="ssrf-free-note">직접 입력해 다른 주소도 시도할 수 있습니다</small></label>
            <div class="input-row"><input id="ssrf-url" v-model="url" autocomplete="off" maxlength="300" spellcheck="false" /></div>
            <div class="request-preview"><div class="preview-label">요청</div><code>POST {{ API }}/preview  {{ requestBody }}</code></div>
            <div class="lab-actions"><button class="run-button ssrf-run" :class="{ busy: loading }" :disabled="loading" :aria-busy="loading"><span class="run-label run-idle" :aria-hidden="loading">미리보기 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!loading">가져오는 중…</span></button></div>
          </form>
        </article>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <article v-if="result" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading">
          <div class="response-heading"><div><div class="eyebrow muted">LINK PREVIEW</div><h2>게시글 미리보기</h2></div><span class="ssrf-server-badge" :class="{ secure: isSecure }">{{ isSecure ? '안전한 서버' : '취약한 서버' }}</span></div>
          <template v-if="data">
            <div class="ssrf-compare">
              <div class="ssrf-compare-col">
                <div class="ssrf-compare-label">① 공격자 브라우저로 직접 열기</div>
                <div class="ssrf-browser">
                  <div class="ssrf-browser-bar"><i></i><i></i><i></i><span>{{ data.url }}</span></div>
                  <div v-if="directOpen" class="ssrf-browser-body" :class="{ fail: !directOpen.ok }"><b>{{ directOpen.ok ? '페이지가 열렸습니다' : '사이트에 연결할 수 없음' }}</b><p>{{ directOpen.text }}</p></div>
                  <div v-else class="ssrf-browser-body"><b>—</b><p>실습 범위 밖의 주소입니다.</p></div>
                </div>
              </div>
              <div class="ssrf-compare-col">
                <div class="ssrf-compare-label">② 게시글에 붙여넣기 → 서버가 대신 접속</div>
                <div class="ssrf-post">
                  <div class="ssrf-post-head"><span class="ssrf-avatar">공</span><div><b>공격자</b><small>게시글 작성 중 · 링크 미리보기</small></div></div>
                  <p class="ssrf-post-text"><span class="ssrf-post-link">{{ data.url }}</span></p>
                  <div v-if="data.preview" class="ssrf-card" :class="{ inside: zone && zone !== 'public' }">
                    <small>{{ data.preview.site }}</small>
                    <b>{{ data.preview.title }}</b>
                    <p v-if="data.preview.description">{{ data.preview.description }}</p>
                  </div>
                  <div v-else class="ssrf-card ssrf-card-empty"><small>{{ data.request?.host || '미리보기 없음' }}</small><b>미리보기를 불러오지 못했습니다</b><p>{{ data.fetch_error.message }}</p></div>
                </div>
              </div>
            </div>
            <div class="response-explain ssrf-explain">{{ previewExplain }}</div>

            <div v-if="evaluation?.loot" class="ssrf-loot" role="status">
              <b>공격자가 얻은 정보</b>
              <ul><li v-for="item in evaluation.loot" :key="item.label"><span>{{ item.label }}</span><code>{{ item.value }}</code></li></ul>
              <p>이 값은 서버가 내부에서 가져온 응답에 들어 있던 실제 값입니다. 공격자는 이 키로 내부 관리 API나 클라우드 저장소를 직접 호출할 수 있습니다.</p>
            </div>
            <div v-else-if="evaluation?.stage === 'reached'" class="ssrf-reached" role="status"><b>내부에 닿았습니다</b> 아직 비밀 값은 없습니다. 응답 원문에 보이는 경로를 따라가 보세요.</div>

            <div class="ssrf-sim-controls"><button v-if="!isSecure" type="button" class="run-button lab-secure-run" :disabled="loading" @click="openSecure">안전한 서버였다면? →</button></div>
          </template>
          <div v-else class="result-summary">{{ result.error.message }}</div>
        </article>

        <article v-if="result" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">SERVER RESPONSE</div><h2>서버가 보낸 요청과 받아 온 응답</h2></div><span class="response-status" :class="{ 'lab-status-error': !result.ok || !data?.response || data.response.status !== 200 }"><i></i> {{ !result.ok ? '400 Bad Request' : data.response ? `${data.response.status}` : '요청 안 함' }}</span></div>
          <template v-if="data?.request">
            <div class="ssrf-block-label">서버가 보낸 요청 <small>요청을 보낸 것은 공격자 브라우저가 아니라 서버입니다</small></div>
            <div class="ssrf-trace">
              <pre class="ssrf-source">{{ requestLine }}</pre>
              <dl><div><dt>연결한 IP</dt><dd>{{ data.request.ip || '연결하지 않음' }}</dd></div><div><dt>구역</dt><dd>{{ zone ? ZONE_LABELS[zone] : '실습 범위 밖' }}</dd></div></dl>
            </div>
          </template>
          <template v-if="data?.response">
            <template v-if="data.response.body !== null">
              <div class="ssrf-block-label">응답 원문 <small>취약한 서버는 받아 온 내용을 그대로 돌려줍니다</small></div>
              <pre class="ssrf-source">{{ data.response.body }}</pre>
            </template>
            <div v-else class="response-explain">안전한 서버는 응답 원문을 돌려주지 않고, 링크 카드에 필요한 제목과 설명만 보여 줍니다.</div>
          </template>
          <div class="lab-verdict" :class="result.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'"><b>{{ result.evaluation.success ? '실습 성공' : isSecure ? '안전한 서버의 처리 결과' : '아직 성공하지 못했습니다' }}</b><p>{{ result.evaluation.reason }}</p></div>
        </article>

        <article v-if="progress?.solved" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">CODE REVIEW</div><h2>취약한 코드와 안전한 코드</h2></div></div>
          <div class="lab-code-grid">
            <div><div class="lab-code-label lab-code-bad">취약한 코드 · vulnerable.py</div><pre class="lab-code">{{ progress.code.vulnerable }}</pre></div>
            <div><div class="lab-code-label lab-code-good">안전한 코드 · secure.py</div><pre class="lab-code">{{ progress.code.secure }}</pre></div>
          </div>
          <ul class="lab-defense"><li v-for="item in progress.defense" :key="item">{{ item }}</li></ul>
        </article>
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>Server-Side Request Forgery</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">POST</span> JSON 요청 본문</b></div><div class="info-item"><small>대상 기능</small><b>게시글 링크 미리보기</b></div></article>
        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <template v-if="progress">
            <p v-if="progress.solved">실습을 완료했습니다. 다른 내부 주소와 코드 비교도 살펴보세요.</p>
            <ol v-if="progress.hints.length" class="lab-hints"><li v-for="hint in progress.hints" :key="hint">{{ hint }}</li></ol>
            <p v-if="!progress.solved && progress.next_hint_in">{{ progress.next_hint_in }}번 더 실패하면 다음 힌트가 공개됩니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <p v-else-if="!progress.solved && !progress.next_hint_in">모든 힌트가 공개되었습니다.</p>
            <div class="tip-divider"></div><small>실패 {{ progress.failures }}회 · 힌트는 {{ progress.failures_per_hint }}번 실패할 때마다 하나씩 공개됩니다.</small>
          </template>
          <p v-else>미리보기를 보내면 진행 상황에 따라 힌트가 공개됩니다.</p>
        </article>
        <div class="safety-note"><span>ⓘ</span><p>내부 서비스는 다른 실습과 분리된 전용 컨테이너의 가상 서비스입니다. 서버는 이 컨테이너 밖으로는 요청을 보내지 않으며, 모든 값은 가짜 데이터입니다.</p></div>
      </aside>
    </div>
  </div>
</template>
