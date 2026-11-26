<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
// 패널·탭 등 실습 페이지 공통 레이아웃은 SQLi 화면의 스타일을 재사용한다.
import '../sqli/sqli.css'
import '../lab-common.css'
import './xss.css'

const API = '/api/lessons/xss'

const activeSection = ref('intro')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

// ── 입력 도우미: 태그 → 이벤트 → 실행 코드 조각을 골라 검색어를 조립한다 ──────────
const TAGS = [
  { id: 'text', label: '글자만', desc: '태그 없이 평범한 글자를 넣습니다. 검색어가 응답에 그대로 반사되는지 확인할 때 씁니다.' },
  { id: 'b', label: '<b>', desc: '<b>…</b>는 글자를 굵게 만드는 태그입니다. 피해자 화면에서 글자가 굵게 보이면 입력이 HTML로 해석된다는 뜻입니다.' },
  { id: 'img', label: '<img>', desc: '<img src=주소>는 이미지를 불러오는 태그입니다. src=x 처럼 없는 주소를 주면 불러오기에 실패합니다.' },
  { id: 'svg', label: '<svg>', desc: '<svg>는 그림을 그리는 태그입니다. 화면에 그려지는 순간 onload 이벤트가 발생합니다.' },
]
const EVENTS = {
  img: { id: 'onerror', label: 'onerror', desc: 'onerror=코드 는 이미지 불러오기에 실패했을 때 코드를 실행하라는 이벤트 속성입니다.' },
  svg: { id: 'onload', label: 'onload', desc: 'onload=코드 는 요소가 화면에 그려졌을 때 코드를 실행하라는 이벤트 속성입니다.' },
}
const CODES = [
  { id: 'alert', code: 'alert(1)', label: '경고창', desc: 'alert(1)은 경고창을 띄웁니다. 코드가 실행되었는지 확인하는 가장 간단한 방법입니다.' },
  { id: 'send', code: 'labSendToAttacker(document.cookie)', label: '쿠키 전송', desc: 'labSendToAttacker(document.cookie)는 피해자의 쿠키를 공격자 서버로 보냅니다. 이 실습에만 있는 가짜 전송 함수이며 외부로 나가는 데이터는 없습니다.' },
]

const tag = ref('text')
const useEvent = ref(false)
const codeId = ref('alert')
const query = ref('이방인')

const selectedEvent = computed(() => EVENTS[tag.value] || null)
const selectedCode = computed(() => CODES.find((c) => c.id === codeId.value))
const pieces = computed(() => {
  const list = [TAGS.find((t) => t.id === tag.value)]
  if (selectedEvent.value && useEvent.value) list.push(selectedEvent.value, selectedCode.value)
  return list
})

function compose() {
  const code = selectedCode.value.code
  if (tag.value === 'b') return '<b>이방인</b>'
  if (tag.value === 'img') return useEvent.value ? `<img src=x onerror=${code}>` : '<img src=x>'
  if (tag.value === 'svg') return useEvent.value ? `<svg onload=${code}>` : '<svg>'
  return '이방인'
}
function pickTag(id) {
  tag.value = id
  if (!EVENTS[id]) useEvent.value = false
  query.value = compose()
}
function pickEvent(on) {
  useEvent.value = on
  query.value = compose()
}
function pickCode(id) {
  codeId.value = id
  query.value = compose()
}

// ── 공격 링크와 요청 ─────────────────────────────────────────────────────
const attackLink = computed(() => `${window.location.origin}/search?q=${encodeURIComponent(query.value)}`)
function requestUrl(path, value) { return `${path}?q=${encodeURIComponent(value)}` }
function shortLink(link, size) { return link.length > size ? `${link.slice(0, size)}…` : link }

const loading = ref(false)
const error = ref('')
const result = ref(null)
const progress = ref(null)
const sentLink = ref('')

async function readJson(response) {
  try { return await response.json() } catch { return null }
}

// ── 피해자 브라우저 시뮬레이션 ─────────────────────────────────────────────
// 응답 HTML은 앱과 격리된 sandbox iframe(allow-same-origin 없음) 안에서만 렌더링한다.
// 실제 정보 탈취 코드는 쓰지 않고, 피해자 프레임 안에만 존재하는 실습 전용 장치를 둔다.
//  - document.cookie: 가짜 피해자 쿠키를 돌려준다 (HttpOnly를 켜면 세션 쿠키는 숨겨진다).
//  - labSendToAttacker(data): "공격자 서버로 전송"을 흉내 내어 부모 화면의 로그 패널로만 보낸다.
//  - alert/confirm/prompt: 브라우저가 경고창을 막는 경우에도 실행 사실을 알 수 있게 부모에 알린다.
const SCRIPT_END = '</' + 'script>'
const FRAME_STYLE = '<style>body{margin:0;padding:14px 16px;font:14px/1.7 "Noto Sans KR",sans-serif;color:#2c3a33;background:#fff}.summary{margin:0 0 10px;font-weight:400}.books{margin:0;padding:0;list-style:none}.books li{display:flex;justify-content:space-between;gap:10px;padding:8px 0;border-top:1px solid #edf0ee}.books span{color:#7b8a81;font-size:13px}.empty{margin:0;color:#8a958e}img{max-width:100%}</style>'
const VICTIM_SESSION = 'session=victim-7f3a9c21'
const VICTIM_OTHER = 'theme=light'

const victimFrame = ref(null)
const victimKey = ref(0) // 같은 내용을 다시 열어도 프레임을 새로 불러오도록 매번 바꾼다.
const victimServer = ref('vulnerable')
const victimSource = ref('')
// The victim frame grows to fit the response so it never shows an inner scrollbar (e.g. a
// 300x150 <svg> payload or the full book list). The sandboxed frame cannot be measured from
// here, and its own timing is unreliable while offscreen, so the same HTML is laid out once in
// a hidden, script-less probe frame at the same width. Capped so a payload cannot stretch the page endlessly.
const FRAME_MIN_HEIGHT = 150
const FRAME_MAX_HEIGHT = 600
const victimHeight = ref(FRAME_MIN_HEIGHT)
let measureToken = 0

async function measureVictim(doc) {
  const token = ++measureToken
  await nextTick()
  const width = victimFrame.value?.clientWidth
  if (!width) return
  const probe = document.createElement('iframe')
  // allow-same-origin without allow-scripts: the payload never runs here, but the page can read the layout.
  probe.setAttribute('sandbox', 'allow-same-origin')
  probe.setAttribute('aria-hidden', 'true')
  probe.tabIndex = -1
  probe.style.cssText = `position:absolute;left:-10000px;top:0;width:${width}px;height:${FRAME_MIN_HEIGHT}px;border:0;visibility:hidden`
  const loaded = new Promise((resolve) => probe.addEventListener('load', resolve, { once: true }))
  probe.srcdoc = doc
  document.body.appendChild(probe)
  try {
    await loaded
    const body = probe.contentDocument?.body
    if (!body || token !== measureToken) return
    const height = Math.ceil(body.getBoundingClientRect().height)
    victimHeight.value = Math.min(FRAME_MAX_HEIGHT, Math.max(FRAME_MIN_HEIGHT, height))
  } finally {
    probe.remove()
  }
}
const httpOnly = ref(false)
const attackerLog = ref([])
const executed = ref(null)

const victimDoc = computed(() => {
  const visible = httpOnly.value ? VICTIM_OTHER : `${VICTIM_SESSION}; ${VICTIM_OTHER}`
  const shim = `<script>(function(){function n(m){try{parent.postMessage(m,'*')}catch(e){}}['alert','confirm','prompt'].forEach(function(k){var o=window[k];window[k]=function(m){n({source:'xss-lab-frame',kind:k,message:String(m)});try{return o.call(window,m)}catch(e){}}});try{Object.defineProperty(document,'cookie',{get:function(){return ${JSON.stringify(visible)}},set:function(){}})}catch(e){}window.labSendToAttacker=function(d){n({source:'xss-lab-victim',data:String(d)})}})();${SCRIPT_END}`
  return `<!doctype html><html><head><meta charset="utf-8">${FRAME_STYLE}${shim}</head><body>${victimSource.value}</body></html>`
})

function openVictim(html, server) {
  victimServer.value = server
  victimSource.value = html
  attackerLog.value = []
  executed.value = null
  victimKey.value += 1
  measureVictim(victimDoc.value)
}

// "피해자에게 링크 보내기": 취약한 서버에 요청하고, 응답을 피해자 브라우저에서 연다.
async function sendLink() {
  loading.value = true
  error.value = ''
  try {
    const body = await readJson(await fetch(requestUrl(`${API}/search`, query.value)))
    if (!body) throw new Error('서버 응답을 해석하지 못했습니다.')
    if (body.progress) progress.value = body.progress
    result.value = body
    sentLink.value = attackLink.value
    if (body.ok) openVictim(body.data.html, 'vulnerable')
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}

// 같은 응답을 HttpOnly 설정만 바꿔 다시 연다 (서버에 다시 요청하지 않는다).
function reopenVictim() {
  if (result.value?.ok) openVictim(result.value.data.html, 'vulnerable')
}

// 같은 검색어를 안전한 서버로 보냈다면 어떻게 되는지 보여 준다 (진행 상태에는 반영하지 않음).
async function openSecure() {
  loading.value = true
  error.value = ''
  try {
    const body = await readJson(await fetch(requestUrl(`${API}/secure/search`, result.value.data.query)))
    if (!body?.ok) throw new Error(body?.error?.message || '안전한 서버 응답을 불러오지 못했습니다.')
    openVictim(body.data.html, 'secure')
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}

const victimExplain = computed(() => {
  if (victimServer.value === 'secure') {
    return '안전한 서버는 검색어를 이스케이프해 글자로 출력했습니다. 코드가 실행되지 않으므로 피해자에게는 입력한 문자열이 글자 그대로 보이고, 공격자 서버에는 아무것도 도착하지 않습니다.'
  }
  if (attackerLog.value.length && attackerLog.value[0].httpOnly) {
    return '세션 쿠키에 HttpOnly가 적용되어 스크립트가 세션 값을 읽지 못했습니다. 다만 코드 자체는 여전히 실행되었으므로 화면 변조나 몰래 요청 보내기는 막지 못합니다. HttpOnly는 피해를 줄이는 추가 방어이고, 근본 해결은 출력 이스케이프입니다.'
  }
  if (attackerLog.value.length) {
    return '피해자 화면에는 평범한 검색 결과만 보이지만, 그 사이 세션 쿠키가 공격자 서버에 도착했습니다. 공격자는 이 값으로 피해자인 척 로그인 상태를 이어받을 수 있습니다(세션 탈취).'
  }
  if (executed.value) {
    return `피해자 브라우저에서 ${executed.value.kind}(${executed.value.message})이(가) 실행되었습니다. 경고창 대신 정보를 빼내는 코드를 넣으면 실제 피해로 이어집니다. 입력 도우미의 실행 코드를 '쿠키 전송'으로 바꿔 보세요.`
  }
  if (result.value?.evaluation?.success) return '피해자 브라우저에서 코드가 실행되는 중입니다…'
  return result.value?.evaluation?.reason || ''
})

function onFrameMessage(event) {
  if (!victimFrame.value || event.source !== victimFrame.value.contentWindow) return
  const data = event.data || {}
  if (data.source === 'xss-lab-frame') {
    executed.value = { kind: data.kind, message: data.message }
  } else if (data.source === 'xss-lab-victim') {
    const now = new Date()
    const time = [now.getHours(), now.getMinutes(), now.getSeconds()].map((n) => String(n).padStart(2, '0')).join(':')
    attackerLog.value.unshift({ time, data: data.data, httpOnly: httpOnly.value })
  }
}

async function loadProgress() {
  try {
    const body = await readJson(await fetch(`${API}/progress`))
    if (body?.ok) progress.value = body.data.progress
  } catch {
    // 진행 상태는 첫 요청 때 다시 받아온다.
  }
}

onMounted(() => {
  window.addEventListener('message', onFrameMessage)
  loadProgress()
})
onUnmounted(() => window.removeEventListener('message', onFrameMessage))
</script>

<template>
  <div class="content lab-content lab-page">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> REFLECTED XSS</div><h1>반사형 크로스 사이트 스크립팅</h1><p>검색어가 이스케이프 없이 결과 화면에 출력될 때, 입력이 코드로 실행되는 과정을 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="item in sections" :key="item.id" class="lesson-tab" :class="{ selected: activeSection === item.id }" @click="activeSection = item.id">
        <span>{{ item.number }}</span>{{ item.label }}
      </button>
    </nav>

    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">01 · OVERVIEW</div><h2>반사형 XSS(Reflected XSS)란?</h2><p>반사형 XSS는 요청에 담긴 입력값이 같은 응답에 그대로 되돌아와(반사되어), <strong>브라우저가 그 입력을 글자가 아닌 코드로 실행하는 취약점</strong>입니다.<br />입력이 서버에 저장되지 않고 한 번의 요청과 응답 안에서 일어나기 때문에 비지속형(Non-persistent) XSS라고도 부르며, 실제로 <strong>가장 흔하게 발견되는 XSS 유형</strong>입니다.</p><p>브라우저는 서버가 보낸 HTML 안에서 어디까지가 사이트의 글자이고 어디부터가 코드인지를 &lt; &gt; 같은 기호로 구분합니다.<br />서버가 사용자 입력을 그대로 끼워 넣으면, 입력에 섞인 태그와 스크립트가 <strong>사이트가 만든 코드와 구분되지 않습니다</strong>.<br />그래서 브라우저는 공격자가 넣은 코드를 정상 사이트의 코드로 믿고, <strong>그 사이트의 권한으로 실행합니다</strong>.</p><p>이 실습에서는 도서 검색어를 결과 메시지에 그대로 출력하는 검색 기능을 이용해, 입력한 문자열이 코드로 실행되는 과정을 확인합니다.<br />실습 결과는 앱과 격리된 프레임 안에서만 렌더링되므로 입력한 코드가 실습 화면 밖에 영향을 주지 않습니다. 실습 환경 밖에서는 사용하지 마세요.</p></article>

      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>PROCESS</span><h3>공격 진행 과정</h3></div>
        <div class="cause-row"><span class="cause-number">1</span><div><h3>입력이 반사되는 곳 찾기</h3><p>공격자는 검색창, 오류 메시지, 로그인 후 이동 주소처럼 입력값이 화면에 다시 출력되는 곳을 찾습니다.<br />글자나 간단한 태그를 넣어 보고, <strong>응답에 변형 없이 나오는지</strong> 확인합니다.</p><code>/search?q=&lt;b&gt;test&lt;/b&gt;  →  응답: &lt;p&gt;&lt;b&gt;test&lt;/b&gt; 검색 결과 0건&lt;/p&gt;</code></div></div>
        <div class="cause-row"><span class="cause-number">2</span><div><h3>악성 링크 만들기</h3><p>코드가 실행되는 입력을 찾으면, 그 입력을 URL 파라미터에 넣은 링크를 만듭니다.<br />예를 들어 피해자의 쿠키를 공격자 서버로 보내는 코드를 넣습니다. <strong>링크의 도메인은 진짜 사이트 주소입니다</strong>.</p><code>https://shop.example/search?q=&lt;img src=x onerror="(쿠키를 공격자 서버로 보내는 코드)"&gt;</code></div></div>
        <div class="cause-row"><span class="cause-number">3</span><div><h3>피해자에게 전달하기</h3><p>메일, 메신저, 게시판, SNS로 링크를 보내 피해자가 누르게 만듭니다.<br />긴 코드가 보이지 않도록 단축 URL로 감싸거나 URL 인코딩으로 알아보기 어렵게 만들기도 합니다.</p><code>"주문하신 책 검색 결과입니다 👉 https://bit.ly/…"</code></div></div>
        <div class="cause-row"><span class="cause-number">4</span><div><h3>피해자 브라우저에서 실행</h3><p>피해자가 링크를 누르면 서버가 검색어를 그대로 반사하고, 피해자 브라우저는 그 코드를 진짜 사이트의 코드로 실행합니다.<br />화면은 평범한 검색 결과처럼 보이지만, <strong>그 사이 피해자의 쿠키가 공격자 서버로 전송됩니다</strong>.</p><code>공격자 서버 로그: GET /?c=session=8f3a…  (피해자의 세션)</code></div></div>
      </article>

      <div class="reading-cards"><article class="panel reading-card"><span class="reading-card-icon">⚠</span><h3>어떤 피해가 생기나요?</h3><p><b>세션 탈취:</b> 쿠키에 HttpOnly가 없으면 document.cookie를 공격자 서버로 보내 계정을 가로챕니다.<br /><b>사용자 몰래 요청:</b> 피해자 권한으로 비밀번호 변경, 글 작성, 송금 같은 요청을 보냅니다.<br /><b>피싱:</b> 진짜 도메인 위에 가짜 로그인 폼을 띄웁니다. 주소창이 정상이라 알아채기 어렵습니다.<br /><b>기타:</b> 키 입력 가로채기, 화면 변조, 악성 사이트로 이동시키기.</p></article><article class="panel reading-card"><span class="reading-card-icon">⌕</span><h3>실제 사례</h3><p><b>Apache 재단 (2010):</b> 이슈 트래커에 "오류가 나요"라는 글과 단축 URL을 올려, 세션 쿠키를 노리는 XSS 링크를 관리자들이 누르게 했습니다. 비밀번호 재사용까지 겹쳐 서버 root 권한이 침해되었습니다.<br /><b>eBay (2016):</b> 로그인 페이지의 URL 파라미터가 그대로 출력되어, 진짜 ebay.com 주소에서 가짜 로그인 창을 띄울 수 있었습니다.<br /><b>Fortnite (2019):</b> 방치된 옛 서브도메인의 XSS와 로그인 리다이렉트 허점을 엮어, 링크 클릭만으로 계정 토큰을 탈취할 수 있었습니다.</p></article></div>
    </section>

    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">02 · ROOT CAUSE</div><h2>사용자 입력을 이스케이프하지 않고 HTML에 출력하는 것이 원인입니다.</h2><p>이 실습의 검색 API는 URL의 q 값을 결과 메시지 HTML에 문자열로 이어 붙입니다.<br />입력에 &lt; 와 &gt; 가 들어 있으면 브라우저는 이를 글자가 아니라 태그로 해석하고, 태그 안의 이벤트 속성이나 스크립트를 실행합니다.</p><p>문제는 입력을 받는 순간이 아니라 <strong>출력하는 순간에 생깁니다</strong>.<br />같은 문자열이라도 <strong>글자로 출력하면 안전하고, HTML 코드의 일부로 출력하면 위험합니다</strong>.</p></article>

      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row"><span class="cause-number">A</span><div><h3>이스케이프 없는 출력</h3><p>검색어가 <strong>HTML 문법과 구분되지 않은 채</strong> 응답에 들어갑니다.<br />문자열을 직접 이어 붙이거나, 템플릿의 자동 이스케이프를 |safe, v-html, innerHTML 등으로 꺼 버리는 경우입니다.</p><code>f'&lt;p&gt;{query} 검색 결과&lt;/p&gt;'</code></div></div>
        <div class="cause-row"><span class="cause-number">B</span><div><h3>출력 위치(컨텍스트)를 고려하지 않음</h3><p>HTML 본문, 태그 속성 값, 자바스크립트 문자열, URL은 <strong>각각 위험한 문자가 다릅니다</strong>.<br />HTML 본문용 이스케이프만 하고 속성이나 &lt;script&gt; 안에 출력하면 다른 방식으로 탈출할 수 있습니다.</p><code>&lt;a href="{url}"&gt;  →  javascript:alert(1)</code></div></div>
        <div class="cause-row"><span class="cause-number">C</span><div><h3>블랙리스트 필터에 의존</h3><p>&lt;script&gt; 문자열만 막는 필터는 &lt;img onerror&gt;, &lt;svg onload&gt;, 대소문자 섞기, 인코딩 등으로 쉽게 우회됩니다.<br />위험한 것을 하나씩 막는 방식으로는 <strong>모든 경우를 막을 수 없습니다</strong>.</p><code>&lt;ScRiPt&gt;  &lt;svg/onload=…&gt;  &lt;img src=x onerror=…&gt;</code></div></div>
      </article>

      <article class="panel flow-panel">
        <div class="lesson-block-title"><span>ATTACK</span><h3>공격 방법 (반사형 XSS)</h3></div>
        <div class="flow-step"><span>1</span><div><b>공격 링크 열기</b><p>피해자가 공격 링크를 열면, 링크에 담긴 검색어가 URL의 q 파라미터로 서버에 전송됩니다.</p><code>GET /api/lessons/xss/search?q=&lt;img src=x onerror=alert(1)&gt;</code></div><i>↓</i></div>
        <div class="flow-step"><span>2</span><div><b>서버가 문자열을 이어 붙임</b><p>서버는 검색어를 <strong>이스케이프하지 않고 HTML 문자열에 그대로 넣습니다</strong>.</p><code>f'&lt;p&gt;{query} 검색 결과 0건&lt;/p&gt;'</code></div><i>↓</i></div>
        <div class="flow-step"><span>3</span><div><b>응답에 코드가 섞임</b><p>응답 HTML 안에서 사이트가 만든 태그와 사용자가 넣은 태그가 구분되지 않습니다.</p><code>&lt;p&gt;&lt;img src=x onerror=alert(1)&gt; 검색 결과 0건&lt;/p&gt;</code></div><i>↓</i></div>
        <div class="flow-step"><span>4</span><div><b>브라우저가 실행</b><p>브라우저는 이미지 x를 불러오다 실패하고, onerror 속성에 적힌 alert(1)을 실행합니다.</p></div></div>
      </article>

    </section>

    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel scenario-panel"><div class="panel-title"><span class="panel-icon target-icon">▤</span><div><h2>시나리오</h2><p>온라인 서점의 도서 검색은 결과 화면에 사용자가 입력한 검색어를 그대로 다시 보여 줍니다.</p></div></div><p class="scenario-text">공격자인 여러분은 이 검색 기능이 URL의 q 값을 이스케이프하지 않고 결과 메시지에 출력한다는 것을 발견했습니다.<br />검색어 자리에 코드를 넣은 공격 링크를 만들어, 서점에 로그인해 있는 회원(피해자)에게 보냅니다.<br />피해자가 링크를 열면 그 코드가 피해자의 브라우저에서 실행되고, 세션 쿠키가 공격자 서버로 전송됩니다.</p></article>

        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>공격 링크를 만들어 피해자 브라우저에서 코드가 실행되게 만들어 보세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>입력 도우미로 검색어 조각을 조립합니다.</p></div><div><span>02</span><p>공격 링크를 피해자에게 보냅니다.</p></div><div><span>03</span><p>피해자 화면과 공격자 서버 로그를 확인합니다.</p></div></div></article>

        <article class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>공격 링크 만들기</h2></div><span class="method-pill">GET</span></div>
          <p class="exercise-description">이 사이트의 검색 기능은 URL의 <code>q</code> 값을 결과 메시지에 그대로 출력합니다. 검색어 자리에 넣을 내용을 조립해 공격 링크를 만드세요.</p>

          <details class="xss-builder">
            <summary class="xss-builder-head"><b>입력 도우미</b><small>설명과 입력 조각 보기 · 선택한 조각은 검색어에 반영됩니다.</small><span class="xss-builder-toggle" aria-hidden="true"></span></summary>
            <div class="xss-builder-row"><span>① 태그</span><div class="xss-chips"><button v-for="t in TAGS" :key="t.id" type="button" class="xss-chip" :class="{ selected: tag === t.id }" @click="pickTag(t.id)">{{ t.label }}</button></div></div>
            <div class="xss-builder-row"><span>② 이벤트</span><div class="xss-chips">
              <button type="button" class="xss-chip" :class="{ selected: !useEvent }" :disabled="!selectedEvent" @click="pickEvent(false)">없음</button>
              <button type="button" class="xss-chip" :class="{ selected: useEvent }" :disabled="!selectedEvent" @click="pickEvent(true)">{{ selectedEvent ? selectedEvent.label : 'onerror / onload' }}</button>
              <small v-if="!selectedEvent" class="xss-chip-note">&lt;img&gt; 또는 &lt;svg&gt;를 고르면 선택할 수 있습니다.</small>
            </div></div>
            <div class="xss-builder-row"><span>③ 실행 코드</span><div class="xss-chips">
              <button v-for="c in CODES" :key="c.id" type="button" class="xss-chip" :class="{ selected: codeId === c.id && useEvent }" :disabled="!useEvent" @click="pickCode(c.id)">{{ c.label }}</button>
              <small v-if="!useEvent" class="xss-chip-note">이벤트를 고르면 선택할 수 있습니다.</small>
            </div></div>
            <ul class="xss-pieces"><li v-for="piece in pieces" :key="piece.id">{{ piece.desc }}</li></ul>
          </details>

          <form @submit.prevent="sendLink">
            <label for="xss-query">검색어 (q) <small class="xss-free-note">직접 입력해 다른 공격도 시도할 수 있습니다</small></label>
            <div class="input-row"><input id="xss-query" v-model="query" autocomplete="off" maxlength="200" spellcheck="false" /></div>
            <div class="request-preview"><div class="preview-label">공격 링크</div><code>{{ attackLink }}</code></div>
            <div class="lab-actions"><button class="run-button xss-send" :class="{ busy: loading }" :disabled="loading" :aria-busy="loading"><span class="run-label run-idle" :aria-hidden="loading">피해자에게 링크 보내기 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!loading">보내는 중…</span></button></div>
          </form>
        </article>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <article v-if="result" class="panel response-panel xss-sim" :class="{ refreshing: loading }" :aria-busy="loading">
          <div class="response-heading"><div><div class="eyebrow muted">VICTIM VIEW</div><h2>피해자 시점</h2></div><span class="xss-sim-badge">시뮬레이션</span></div>
          <div class="xss-chat"><span class="xss-chat-avatar">A</span><div class="xss-chat-bubble"><small>알 수 없는 사용자 → 피해자</small><p>찾으시던 책 검색 결과예요! 재고 얼마 안 남았대요 📚</p><span class="xss-chat-link">{{ shortLink(sentLink, 72) }}</span></div></div>

          <template v-if="result.ok">
            <div v-if="executed" class="xss-executed" role="status"><b>스크립트 실행됨</b> 피해자 브라우저에서 <code>{{ executed.kind }}({{ executed.message }})</code>이(가) 호출되었습니다.</div>
            <div class="xss-sim-split">
              <div class="xss-browser">
                <div class="xss-browser-bar"><i></i><i></i><i></i><span>{{ shortLink(sentLink, 60) }}</span></div>
                <iframe :key="victimKey" ref="victimFrame" class="xss-victim-frame" :style="{ height: victimHeight + 'px' }" title="피해자 브라우저" sandbox="allow-scripts allow-modals" :srcdoc="victimDoc"></iframe>
                <small class="xss-browser-note">피해자 브라우저 · {{ victimServer === 'secure' ? '안전한 서버의 응답' : '취약한 서버의 응답' }}</small>
              </div>
              <div class="xss-attacker">
                <div class="xss-attacker-bar">attacker-server · 수신 로그</div>
                <ol v-if="attackerLog.length" class="xss-attacker-log"><li v-for="(entry, i) in attackerLog" :key="i"><span>{{ entry.time }}</span> 수신: <b>{{ entry.data || '(빈 값)' }}</b><em v-if="entry.httpOnly">HttpOnly 적용</em></li></ol>
                <p v-else class="xss-attacker-empty">수신된 데이터가 없습니다.</p>
              </div>
            </div>
            <div class="response-explain xss-sim-explain">{{ victimExplain }}</div>
            <div class="xss-sim-controls">
              <label class="xss-sim-toggle"><input v-model="httpOnly" type="checkbox" @change="reopenVictim" /> 세션 쿠키에 <b>HttpOnly</b> 적용하기</label>
              <button type="button" class="run-button lab-secure-run" :disabled="loading" @click="openSecure">안전한 서버였다면? →</button>
            </div>
          </template>
          <div v-else class="result-summary">{{ result.error.message }}</div>
        </article>

        <article v-if="result" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">SERVER RESPONSE</div><h2>서버 응답 상세</h2></div><span class="response-status" :class="{ 'lab-status-error': !result.ok }"><i></i> {{ result.ok ? '200 OK' : '400 Bad Request' }}</span></div>
          <template v-if="result.ok">
            <div class="xss-block-label">응답 HTML 원문 <small>검색어가 어디에 어떻게 들어갔는지 확인하세요</small></div>
            <pre class="xss-source">{{ result.data.html }}</pre>
          </template>
          <div class="lab-verdict" :class="result.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'"><b>{{ result.evaluation.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b><p>{{ result.evaluation.reason }}</p></div>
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
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>Injection · Cross-Site Scripting</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> URL 쿼리스트링</b></div><div class="info-item"><small>대상 기능</small><b>도서 검색 결과 메시지 · books</b></div></article>
        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <template v-if="progress">
            <p v-if="progress.solved">실습을 완료했습니다. 피해자 시점과 코드 비교를 살펴보세요.</p>
            <ol v-if="progress.hints.length" class="lab-hints"><li v-for="hint in progress.hints" :key="hint">{{ hint }}</li></ol>
            <p v-if="!progress.solved && progress.next_hint_in">{{ progress.next_hint_in }}번 더 실패하면 다음 힌트가 공개됩니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <p v-else-if="!progress.solved && !progress.next_hint_in">모든 힌트가 공개되었습니다.</p>
            <div class="tip-divider"></div><small>실패 {{ progress.failures }}회 · 힌트는 {{ progress.failures_per_hint }}번 실패할 때마다 하나씩 공개됩니다.</small>
          </template>
          <p v-else>링크를 보내면 진행 상황에 따라 힌트가 공개됩니다.</p>
        </article>
        <div class="safety-note"><span>ⓘ</span><p>피해자 화면은 앱과 격리된 프레임에서만 실행되며, 쿠키는 가짜 값이고 외부로 전송되는 데이터는 없습니다.</p></div>
      </aside>
    </div>
  </div>
</template>
