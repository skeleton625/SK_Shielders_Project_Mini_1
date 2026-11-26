<script setup>
import { computed, onMounted, ref } from 'vue'
// 패널·탭 등 실습 페이지 공통 레이아웃은 SQLi 화면의 스타일을 재사용한다.
import '../sqli/sqli.css'
import '../lab-common.css'
import './http-injection.css'

const API = '/api/lessons/http_injection'
const TARGET_HOST = 'vuln-lab.local'
const TARGET_PATH = '/htmli_current_url.php'

const activeSection = ref('intro')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

// ── 1단계: 가상 브라우저 주소창 ─────────────────────────────────────────────
// 입력 도우미: 넣을 위치 → 붙일 내용 조각을 골라 주소창 값을 조립한다.
const BASE_URL = `http://${TARGET_HOST}${TARGET_PATH}`
const POSITIONS = [
  { id: 'path', label: '경로 뒤 (?)', value: '?', desc: '경로 바로 뒤 ? 에 내용을 붙입니다. 이 페이지는 요청 경로와 쿼리 전체를 화면에 출력하므로 ? 뒤 글자도 그대로 반사됩니다.' },
  { id: 'query', label: '쿼리 값 (?lang=)', value: '?lang=', desc: '정상적인 쿼리 파라미터 값처럼 붙입니다. 파라미터 이름이 무엇이든 서버는 URL 전체를 반사하므로 결과는 같습니다.' },
]
const PAYLOADS = [
  { id: 'none', label: '없음', value: '', desc: '아무것도 붙이지 않은 정상 주소입니다. 서버가 주소를 어떻게 출력하는지 먼저 확인할 때 씁니다.' },
  { id: 'text', label: '일반 글자', value: 'hello', desc: '일반 글자는 응답에 글자 그대로 반사됩니다. 어떤 위치의 값이 화면에 나오는지 확인할 때 씁니다.' },
  { id: 'h1', label: '<h1> 제목 태그', value: '<h1>Hacked</h1>', desc: '<h1>은 큰 제목을 만드는 태그입니다. 다만 주소창에 넣은 < > 는 브라우저가 %3C %3E 로 인코딩해서 보냅니다. 응답에 어떻게 반사되는지 확인해 보세요.' },
  { id: 'a', label: '<a> 링크 태그', value: '<a href="http://attacker.example/">Click</a>', desc: '<a>는 다른 사이트로 이동하는 링크를 만드는 태그입니다. 공백과 따옴표(")도 인코딩되므로 요청 패킷에서 어떤 모습이 되는지 함께 살펴보세요.' },
]

const position = ref('path')
const payload = ref('none')

const pieces = computed(() => {
  const list = []
  if (payload.value !== 'none') list.push(POSITIONS.find((p) => p.id === position.value))
  list.push(PAYLOADS.find((p) => p.id === payload.value))
  return list
})

function compose() {
  const content = PAYLOADS.find((p) => p.id === payload.value).value
  if (!content) return position.value === 'query' ? `${BASE_URL}?lang=ko` : BASE_URL
  return BASE_URL + POSITIONS.find((p) => p.id === position.value).value + content
}
function pickPosition(id) { position.value = id; addressBar.value = compose() }
function pickPayload(id) { payload.value = id; addressBar.value = compose() }

const addressBar = ref(BASE_URL)

// 브라우저는 요청을 보내기 전에 URL의 공백, 따옴표, < > ` { } 와 한글 등을 퍼센트 인코딩한다.
// 실제 브라우저(WHATWG URL 규칙)와 같은 효과를 내도록 단순화한 함수이며, #뒤(프래그먼트)는 전송하지 않는다.
const ENCODE_CHARS = new Set([' ', '"', "'", '<', '>', '`', '{', '}'])
function browserEncode(value) {
  let out = ''
  for (const ch of value) {
    const code = ch.codePointAt(0)
    if (code <= 0x20 || code >= 0x7f || ENCODE_CHARS.has(ch)) {
      for (const byte of new TextEncoder().encode(ch)) out += `%${byte.toString(16).toUpperCase().padStart(2, '0')}`
    } else {
      out += ch
    }
  }
  return out
}

function splitAddress(value) {
  let rest = value.trim().replace(/^https?:\/\//i, '')
  rest = rest.split('#')[0]
  const cut = rest.search(/[/?]/)
  const host = cut === -1 ? rest : rest.slice(0, cut)
  let target = cut === -1 ? '/' : rest.slice(cut)
  if (target.startsWith('?')) target = `/${target}`
  return { host: host || TARGET_HOST, target }
}

function buildPacket(host, target) {
  return [
    `GET ${target} HTTP/1.1`,
    `Host: ${host}`,
    'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) LabBrowser/1.0',
    'Accept: text/html,application/xhtml+xml',
    'Accept-Language: ko-KR,ko;q=0.9',
    'Connection: close',
    '',
    '',
  ].join('\n')
}

const encodedPreview = computed(() => {
  const { host, target } = splitAddress(addressBar.value)
  return { host: browserEncode(host), target: browserEncode(target) }
})

// ── 요청 가로채기 (프록시 Intercept ON/OFF) ─────────────────────────────────
const interceptOn = ref(false)
const intercepted = ref(null) // 서버로 가기 전에 멈춘 요청: { original, packet }
const dropped = ref(false)
const lastSent = ref(null) // 서버가 실제로 받은 요청: { packet, tampered }

const loading = ref(false)
const error = ref('')
const result = ref(null)
const secureResult = ref(null)
const view = ref('vulnerable')
const progress = ref(null)

// "이동": 가로채기가 꺼져 있으면 브라우저가 만든 요청을 바로 전송, 켜져 있으면 서버로 가기 전에 멈춘다.
function navigatePage() {
  const { host, target } = encodedPreview.value
  const raw = buildPacket(host, target)
  dropped.value = false
  if (interceptOn.value) {
    intercepted.value = { original: raw, packet: raw }
    return
  }
  submit(raw, raw)
}

function forward() {
  const { original, packet } = intercepted.value
  intercepted.value = null
  submit(packet, original)
}

function drop() {
  intercepted.value = null
  dropped.value = true
}

async function readJson(response) {
  try { return await response.json() } catch { return null }
}

async function post(path, raw, trackProgress = true) {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ raw }),
  })
  const body = await readJson(response)
  if (!body) throw new Error('서버 응답을 해석하지 못했습니다.')
  if (trackProgress && body.progress) progress.value = body.progress
  if (!body.ok) throw new Error(body.error?.message || '요청을 처리하지 못했습니다.')
  return body
}

async function submit(raw, original) {
  loading.value = true
  error.value = ''
  try {
    // 같은 패킷을 취약한 서버와 안전한 서버에 함께 보내, 결과 화면에서 골라 볼 수 있게 한다.
    // 진행 상태(힌트·성공)는 취약한 서버 응답 기준이므로 안전한 서버 응답의 progress는 쓰지 않는다.
    // 실습 식별 쿠키가 먼저 정해지도록 취약한 서버 → 안전한 서버 순서로 보낸다.
    const vulnerable = await post(`${API}/send`, raw)
    const secure = await post(`${API}/secure/send`, raw, false)
    result.value = vulnerable
    secureResult.value = secure
    lastSent.value = { packet: raw, tampered: raw !== original }
  } catch (err) {
    error.value = `${err.message} 백엔드 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}

const shown = computed(() => (view.value === 'secure' && secureResult.value ? secureResult.value : result.value))
const shownResponse = computed(() => shown.value?.data.response)
const shownUrl = computed(() => {
  const request = shown.value?.data.request
  return request ? `http://${request.host}${request.target}` : 'http://(요청 형식 오류)'
})
const statusLine = computed(() => {
  const res = shownResponse.value
  return res ? `${res.status} ${res.reason}` : ''
})

// 응답 패킷 원문: 상태 줄 + 헤더 + 빈 줄 + 본문. 반사된 URL 부분만 강조해 보여 준다.
const MARK_START = 'Your current URL: <i>'
const MARK_END = '</i></p></body>'
const responseParts = computed(() => {
  const res = shownResponse.value
  if (!res) return null
  const head = [`${res.version} ${res.status} ${res.reason}`, ...res.headers.map((h) => `${h.name}: ${h.value}`)].join('\n')
  const body = res.body
  const start = body.indexOf(MARK_START)
  const end = body.lastIndexOf(MARK_END)
  if (res.status !== 200 || start === -1 || end < start) return { head, before: body, reflected: '', after: '' }
  const from = start + MARK_START.length
  return { head, before: body.slice(0, from), reflected: body.slice(from, end), after: body.slice(end) }
})

async function loadProgress() {
  try {
    const body = await readJson(await fetch(`${API}/progress`))
    if (body?.ok) progress.value = body.data.progress
  } catch {
    // 진행 상태는 첫 요청 때 다시 받아온다.
  }
}

onMounted(() => {
  loadProgress()
})
</script>

<template>
  <div class="content lab-content http-injection-page">
    <div class="lab-heading">
      <div>
        <div class="eyebrow">
          <span class="eyebrow-dot"></span>
          HANDS-ON LAB
          <span class="slash">/</span>
          HTTP INJECTION
        </div>
        <h1>HTML Injection - Reflected (URL)</h1>
        <p>요청 URL이 응답 페이지에 그대로 반사될 때, 요청 패킷을 수정해 페이지에 HTML을 끼워 넣는 과정을 확인합니다.</p>
      </div>
    </div>

    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button
        v-for="section in sections"
        :key="section.id"
        class="lesson-tab"
        :class="{ selected: activeSection === section.id }"
        @click="activeSection = section.id"
      >
        <span>{{ section.number }}</span>
        {{ section.label }}
      </button>
    </nav>

    <!-- ── 01 취약점 소개 ─────────────────────────────────────────────── -->
    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>HTML Injection이란?</h2>
        <p>
          사용자가 URL의 GET 파라미터로 전달한 입력값을 웹 애플리케이션이 적절히 검증하거나 인코딩하지 않고 응답 페이지에 그대로 반사(출력)할 때 발생하는 웹 보안 취약점입니다.
        </p>
        <p>
          입력값에 HTML 태그가 포함되어 있으면 브라우저가 이를 일반 텍스트가 아닌 마크업 언어로 해석해 페이지의 레이아웃이나 표시 내용을 바꿀 수 있습니다.
        </p>
        <p>
          그중 <b>Reflected (URL)</b> 유형은 특정 파라미터가 아니라 <b>요청 URL 자체</b>가 반사되는 경우입니다.
          "현재 페이지 주소", "공유용 링크", "이 페이지를 찾을 수 없습니다: /요청경로" 처럼 서버가 요청받은 주소를 화면에 다시 보여 주는 기능에서 자주 발생합니다.
          서버는 Host 헤더와 요청 URI(경로 + 쿼리스트링)를 이어 붙여 출력하므로, 주소의 어느 부분에 넣은 마크업이든 페이지의 일부가 됩니다.
        </p>
        <p>
          이 유형의 특징은 <b>브라우저 주소창만으로는 공격이 잘 되지 않는다</b>는 점입니다.
          브라우저는 요청을 보내기 전에 <code>&lt;</code> <code>&gt;</code> <code>"</code> 같은 문자를 %3C %3E %22 로 인코딩하고, 서버가 이를 디코딩하지 않고 출력하면 화면에는 인코딩된 글자만 보입니다.
          하지만 이는 방어가 아니라 브라우저의 동작일 뿐입니다. 공격자는 프록시(Burp Suite 등)로 요청 패킷을 가로채 인코딩되지 않은 원문으로 고쳐 보내거나, 인코딩을 하지 않는 클라이언트·구형 브라우저·다른 출력 경로를 이용합니다.
        </p>
        <p>
          HTML Injection은 스크립트 실행이 막혀 있어도 성립한다는 점에서 XSS와 구분됩니다.
          <code>&lt;script&gt;</code>나 이벤트 핸들러가 걸러지더라도 <code>&lt;h1&gt;</code>, <code>&lt;a&gt;</code>, <code>&lt;form&gt;</code>, <code>&lt;img&gt;</code> 같은 태그만으로 화면 위조, 피싱 폼 삽입, 정보 유출이 가능하며, 필터가 허술하면 그대로 XSS로 이어집니다.
        </p>
        <p>
          이 실습에서는 현재 URL을 출력하는 페이지에 보낼 요청 패킷을 가로채고, 직접 수정해 응답 HTML에 마크업이 삽입되는 결과를 확인합니다.
        </p>
      </article>

      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon">⚠</span>
          <h3>어떤 피해가 발생하나요?</h3>
          <p>
            <b>화면 위조(콘텐츠 스푸핑):</b> 진짜 도메인 위에 "점검 중입니다", "계정이 정지되었습니다" 같은 허위 공지나 가짜 문구를 띄워 사용자를 속입니다.<br />
            <b>피싱 폼 삽입:</b> <code>&lt;form&gt;</code>과 <code>&lt;input&gt;</code>으로 가짜 로그인 창을 만들어, 입력한 아이디·비밀번호를 공격자 서버로 보내게 합니다. 주소창은 정상 사이트라 알아채기 어렵습니다.<br />
            <b>정보 유출(Dangling Markup):</b> 닫히지 않은 <code>&lt;img src="http://공격자/?</code> 를 넣으면 뒤따르는 페이지 내용(CSRF 토큰 등)이 이미지 주소의 일부로 공격자에게 전송될 수 있습니다.<br />
            <b>악성 링크·XSS로 확장:</b> 악성 사이트 링크를 심거나, 스크립트 필터가 허술하면 세션 탈취 등 XSS 피해로 이어집니다.
          </p>
        </article>

        <article class="panel reading-card">
          <span class="reading-card-icon">⌕</span>
          <h3>실제 사례</h3>
          <p>
            <b>Django Host 헤더 오염 (2012, CVE-2012-4520):</b> 요청의 Host 헤더를 검증 없이 사용해, 공격자가 Host 값을 바꾸면 비밀번호 재설정 메일 링크가 공격자 도메인으로 만들어질 수 있었습니다. 요청 URL 구성 요소를 신뢰해 그대로 출력한 대표적인 사례입니다.<br />
            <b>EFAIL (2018, CVE-2017-17688/17689):</b> 암호화된 메일 앞뒤에 닫히지 않은 <code>&lt;img src="http://공격자/</code> 를 끼워 넣어, 메일 클라이언트가 복호화한 평문을 이미지 주소에 담아 공격자 서버로 보내게 만든 HTML 삽입 공격입니다.<br />
            <b>브라우저 차원의 대응:</b> Chrome은 이런 Dangling Markup 유출을 막기 위해 줄바꿈과 <code>&lt;</code> 가 함께 들어간 리소스 URL 요청을 차단하는 완화책을 도입했습니다.<br />
            <b>버그 바운티:</b> 현재 URL·검색어·오류 메시지가 반사되는 HTML Injection(Content Spoofing)은 지금도 꾸준히 보고되는 유형입니다.
          </p>
        </article>
      </div>
    </section>

    <!-- ── 02 발생 원인 ──────────────────────────────────────────────── -->
    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>사용자 입력 필터링의 부재와 HTTP 응답의 직접적인 결함</h2>
        <p>
          서버가 신뢰할 수 없는 요청 값(Host 헤더, 요청 경로, 쿼리스트링)을 검증이나 이스케이프(Escape) 처리 없이 HTTP 응답의 HTML 문서 구조에 직접 결합하기 때문입니다.
        </p>
        <p>
          브라우저는 응답 HTML을 파싱하면서 입력값 속 태그와 속성을 페이지 요소로 해석할 수 있습니다.
          그 결과 의도하지 않은 마크업이 사용자에게 표시될 수 있습니다.
        </p>
        <p>
          URL 인코딩은 파라미터를 요청으로 전달하는 형식을 처리할 뿐, HTML 응답 문맥의 출력 인코딩을
          대신하지 않습니다. 응답을 만들 때 입력값을 HTML 문맥에 맞게 이스케이프해야 합니다.
        </p>
      </article>

      <article class="panel cause-panel">
        <div class="http-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row">
          <span class="cause-number">A</span>
          <div>
            <h3>요청 URL을 이스케이프 없이 HTML에 삽입</h3>
            <p>
              현재 주소를 보여 주려고 Host 헤더와 REQUEST_URI를 문자열로 이어 붙여 그대로 출력합니다.
              &lt;를 "&amp;lt;"로, &gt;를 "&amp;gt;"로 변환(인코딩)하지 않으면 브라우저가 이를 정상적인 웹 페이지 요소로 해석합니다.
            </p>
            <code>url = "http://" + host + request_uri  →  f"&lt;i&gt;{url}&lt;/i&gt;"</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">B</span>
          <div>
            <h3>요청 헤더와 URL을 신뢰할 수 있는 값으로 착각</h3>
            <p>
              주소나 Host 헤더는 서버 설정에서 온 값처럼 보이지만, 실제로는 클라이언트가 보낸 요청의 일부라 얼마든지 바꿀 수 있습니다.
              폼 입력값만 검증하고 URL과 헤더는 검증 대상에서 빠뜨리는 경우가 많습니다.
            </p>
            <code>Host: &lt;b&gt;fake&lt;/b&gt;  ·  GET /page?&lt;h1&gt;x&lt;/h1&gt; HTTP/1.1</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">C</span>
          <div>
            <h3>브라우저의 URL 인코딩에 의존</h3>
            <p>
              테스트할 때 주소창에 태그를 넣어도 %3C %3E로만 보이니 "안전하다"고 오판합니다.
              하지만 인코딩은 브라우저의 동작일 뿐이며, 프록시·curl·스크립트로 보낸 원본 패킷에는 &lt; &gt;가 그대로 들어 있습니다. 반대로 서버가 URL을 디코딩한 뒤 출력한다면 주소창만으로도 공격이 됩니다.
            </p>
            <code>브라우저: ?%3Ch1%3E  /  프록시 수정: ?&lt;h1&gt;</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">D</span>
          <div>
            <h3>불완전한 입력값 검증 및 필터링</h3>
            <p>
              입력값에서 특정 문자열(&lt;script&gt; 등)만 치환하거나 제거하는 블랙리스트 방식을 사용할 경우,
              다른 HTML 태그(&lt;h1&gt;, &lt;img&gt;, &lt;form&gt;, &lt;iframe&gt; 등)나 대소문자 변형,
              이중 인코딩 등의 우회 기법에 의해 필터링이 쉽게 무력화됩니다.
            </p>
            <code>&lt;ScRiPt&gt;  ·  &lt;form action=//attacker&gt;  ·  %253Ch1%253E</code>
          </div>
        </div>
      </article>

      <article class="panel flow-panel">
        <div class="http-block-title"><span>ATTACK</span><h3>공격 방법</h3></div>
        <div class="flow-step"><span>1</span><div><b>반사 지점 찾기</b><p>현재 주소, 요청 경로, Host 값 또는 오류 메시지가 페이지에 다시 표시되는 위치를 찾습니다. 쿼리스트링에 test123 같은 일반 문자를 붙여 요청하고, 응답에 그대로 나타나는지 확인합니다.</p><code>GET /htmli_current_url.php?test123 → Your current URL: http://…?test123</code></div><i>↓</i></div>
        <div class="flow-step"><span>2</span><div><b>HTML 입력이 어떻게 전달되는지 확인</b><p>주소창에서 &lt;h1&gt;test&lt;/h1&gt;을 보내면 브라우저는 &lt;와 &gt;를 %3C, %3E로 인코딩합니다. 화면에 인코딩된 값이 보이는 것만으로 안전하다고 판단하지 말고, 서버가 응답에 넣기 전 디코딩하거나 출력 인코딩을 생략하는지 확인합니다.</p><code>?%3Ch1%3Etest%3C/h1%3E</code></div><i>↓</i></div>
        <div class="flow-step"><span>3</span><div><b>요청 패킷에서 인코딩된 문자를 수정</b><p>허가된 실습 환경에서 Burp Suite 같은 프록시의 Intercept로 요청을 멈춥니다. 요청 줄의 %3C와 %3E를 &lt;와 &gt;로 바꾸어 전달합니다. 요청 형식이 깨지지 않도록 공백 없는 태그를 사용합니다.</p><code>GET /htmli_current_url.php?&lt;h1&gt;Hacked&lt;/h1&gt; HTTP/1.1</code></div><i>↓</i></div>
        <div class="flow-step"><span>4</span><div><b>서버가 URL을 HTML에 삽입</b><p>취약한 서버가 Host와 요청 URI를 HTML 문맥에 맞게 인코딩하지 않고 문자열로 이어 붙여 응답에 넣으면, 입력한 꺾쇠괄호가 마크업으로 남습니다.</p><code>&lt;p&gt;Your current URL: &lt;i&gt;http://…?&lt;h1&gt;Hacked&lt;/h1&gt;&lt;/i&gt;&lt;/p&gt;</code></div><i>↓</i></div>
        <div class="flow-step"><span>5</span><div><b>응답에서 삽입 결과 확인</b><p>응답 HTML에 &lt;h1&gt; 태그가 그대로 포함되면 브라우저가 이를 일반 문자가 아니라 제목 요소로 렌더링합니다. 실습에서는 응답 패킷과 격리된 미리보기에서 결과를 확인합니다.</p></div><i>↓</i></div>
        <div class="flow-step"><span>6</span><div><b>사용자에게 미치는 영향 이해</b><p>공격자는 가짜 공지나 로그인 폼을 표시해 사용자를 속일 수 있습니다. 스크립트 실행까지 가능해지면 XSS로 이어질 수 있으므로, HTML 문맥에 맞는 출력 인코딩과 신뢰할 수 없는 URL·헤더 값의 검증이 필요합니다.</p></div></div>
      </article>
    </section>

    <!-- ── 03 실습 ──────────────────────────────────────────────────── -->
    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel http-scenario-panel">
          <div class="panel-title"><span class="panel-icon">✎</span><div><h2>시나리오</h2><p>사내 포털 {{ TARGET_HOST }}</p></div></div>
          <p class="http-scenario-text"><b>{{ TARGET_HOST }}</b>는 직원들이 매일 접속하는 사내 포털입니다. 고객 문의에 빠르게 답하려고 만든 안내 페이지 <code>{{ TARGET_PATH }}</code>는 "지금 보고 계신 주소"를 화면에 그대로 보여 주는데, 이 기능을 만든 개발자는 주소에 HTML이 들어올 수 있다는 점을 고려하지 않았습니다. 당신은 이 포털의 보안 점검 담당자로, 주소를 조작한 링크 하나로 진짜 포털 화면 안에 공격자가 원하는 내용을 그려 넣을 수 있는지 확인해야 합니다.</p>
        </article>
        <article class="panel objective-panel">
          <div class="panel-title">
            <span class="panel-icon target-icon">◎</span>
            <div>
              <h2>실습 목표</h2>
              <p>현재 URL을 출력하는 페이지에 요청 패킷을 수정해 HTML 요소를 삽입하세요.</p>
            </div>
          </div>
          <div class="objective-steps">
            <div><span>01</span><p>가로채기 없이 주소창에 태그를 넣어 이동해 결과를 확인합니다.</p></div>
            <div><span>02</span><p>요청 가로채기를 켜고 이동해 요청 패킷을 붙잡습니다.</p></div>
            <div><span>03</span><p>요청 패킷을 고쳐 Forward 하고 응답 결과를 확인합니다.</p></div>
          </div>
        </article>

        <article class="panel exercise-panel">
          <div class="exercise-title">
            <div>
              <div class="eyebrow muted">PRACTICE</div>
              <h2>브라우저 주소창</h2>
            </div>
            <span class="method-pill">GET</span>
          </div>
          <p class="exercise-description">주소를 입력하고 이동을 눌러 보세요. 입력 도우미에서 조각을 고르면 주소가 자동으로 만들어지고, 요청 가로채기를 켜면 서버로 가기 전에 요청 패킷을 수정할 수 있습니다.</p>
          <details class="http-builder">
            <summary class="http-builder-head"><b>입력 도우미</b><small>설명과 입력 조각 보기 · 선택한 조각은 주소창에 반영됩니다.</small><span class="http-builder-toggle" aria-hidden="true"></span></summary>
            <div class="http-builder-row"><span>① 넣을 위치</span><div class="http-chips">
              <button v-for="item in POSITIONS" :key="item.id" type="button" class="http-chip" :class="{ selected: position === item.id }" :disabled="!!intercepted" @click="pickPosition(item.id)">{{ item.label }}</button>
            </div></div>
            <div class="http-builder-row"><span>② 붙일 내용</span><div class="http-chips">
              <button v-for="item in PAYLOADS" :key="item.id" type="button" class="http-chip" :class="{ selected: payload === item.id }" :disabled="!!intercepted" @click="pickPayload(item.id)">{{ item.label }}</button>
            </div></div>
            <ul class="http-pieces"><li v-for="piece in pieces" :key="piece.id">{{ piece.desc }}</li></ul>
          </details>

          <form @submit.prevent="navigatePage">
            <div class="http-browser-bar">
              <span class="http-browser-dots"><i></i><i></i><i></i></span>
              <input
                id="http-injection-address"
                v-model="addressBar"
                aria-label="브라우저 주소창"
                autocomplete="off"
                spellcheck="false"
                maxlength="1000"
                :disabled="!!intercepted"
              />
            </div>

            <div class="http-order-bar">
              <label class="http-switch" :class="{ on: interceptOn }">
                <input v-model="interceptOn" type="checkbox" :disabled="!!intercepted" />
                <span class="http-switch-track" aria-hidden="true"></span>
                <span class="http-switch-copy"><b>요청 가로채기 {{ interceptOn ? 'ON' : 'OFF' }}</b><small>프록시 도구처럼, 요청이 서버로 가기 전에 멈춥니다.</small></span>
              </label>
              <button
                class="run-button http-go"
                :class="{ busy: loading }"
                :disabled="loading || !!intercepted"
                :aria-busy="loading"
              >
                <span class="run-label run-idle" :aria-hidden="loading">이동 <span class="run-arrow">→</span></span>
                <span class="run-label run-busy" :aria-hidden="!loading">요청 중…</span>
              </button>
            </div>
          </form>
        </article>

        <article v-if="intercepted" class="http-proxy" aria-live="polite">
          <div class="http-proxy-bar"><span class="http-proxy-title">⏸ Proxy · Intercept</span><span class="http-proxy-state">Intercept is on</span></div>
          <p class="http-proxy-note">
            요청이 서버로 가기 전에 멈췄습니다. 아직 서버는 이 요청을 받지 못했습니다.
            요청 줄과 헤더를 고친 뒤 <b>Forward</b>를 누르면 고친 그대로(브라우저 인코딩 없이) 서버에 전달되고, <b>Drop</b>을 누르면 요청이 버려집니다.
          </p>
          <label for="http-proxy-packet" class="http-proxy-label">Raw HTTP Request · 수정 가능</label>
          <textarea
            id="http-proxy-packet"
            v-model="intercepted.packet"
            class="http-proxy-body"
            rows="8"
            spellcheck="false"
            autocomplete="off"
            maxlength="4096"
          ></textarea>
          <div class="http-proxy-actions">
            <button type="button" class="http-proxy-reset" :disabled="intercepted.packet === intercepted.original" @click="intercepted.packet = intercepted.original">원래대로</button>
            <button type="button" class="http-proxy-drop" @click="drop">Drop</button>
            <button type="button" class="http-proxy-forward" :disabled="!intercepted.packet.trim()" @click="forward">Forward →</button>
          </div>
        </article>
        <div v-if="dropped" class="alert http-dropped">요청을 버렸습니다(Drop). 서버에는 아무 요청도 전달되지 않았습니다.</div>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <article v-if="result" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading">
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">SERVER RESPONSE</div>
              <h2>요청 결과</h2>
            </div>
            <span class="response-status" :class="{ 'lab-status-error': shownResponse.status !== 200 }"><i></i> {{ statusLine }}</span>
          </div>

          <div class="http-view-switch" role="tablist" aria-label="응답을 볼 서버 선택">
            <button type="button" role="tab" :aria-selected="view === 'vulnerable'" :class="{ selected: view === 'vulnerable' }" @click="view = 'vulnerable'">취약한 서버</button>
            <button type="button" role="tab" :aria-selected="view === 'secure'" :class="{ selected: view === 'secure' }" @click="view = 'secure'">안전한 서버</button>
          </div>

          <div v-if="lastSent" class="http-sent">
            <div class="http-sent-head">
              <small>서버가 받은 요청 패킷</small>
              <span v-if="lastSent.tampered" class="http-tampered">가로채서 수정됨</span>
              <span v-else class="http-untouched">브라우저가 보낸 그대로</span>
            </div>
            <pre>{{ lastSent.packet.trimEnd() }}</pre>
          </div>

          <div class="http-block-label">브라우저 렌더링 결과 <small>응답 HTML을 브라우저가 그린 모습입니다</small></div>
          <div class="http-browser">
            <div class="http-browser-top"><span class="http-browser-dots"><i></i><i></i><i></i></span><span class="http-browser-url">{{ shownUrl }}</span></div>
            <iframe
              :key="`${view}-${shownResponse.body.length}-${shownUrl}`"
              class="http-render-frame"
              sandbox=""
              title="응답 렌더링 결과"
              :srcdoc="shownResponse.body"
            ></iframe>
          </div>

          <div class="http-block-label">응답 패킷 원문 <small>강조된 부분이 요청에서 반사된 URL입니다</small></div>
          <pre class="http-packet-view">{{ responseParts.head }}

{{ responseParts.before }}<mark v-if="responseParts.reflected">{{ responseParts.reflected }}</mark>{{ responseParts.after }}</pre>

          <div v-if="shown.data.problem" class="response-explain">{{ shown.data.problem }}</div>

          <div class="lab-verdict" :class="shown.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'">
            <b v-if="view === 'secure'">{{ shown.evaluation.success ? '안전한 서버에서도 삽입됨' : '안전한 서버: 삽입되지 않음' }}</b>
            <b v-else>{{ shown.evaluation.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b>
            <p v-if="view === 'secure' && !shown.evaluation.success">
              안전한 서버는 같은 요청 패킷을 받았지만 URL을 HTML 인코딩해 출력했습니다. &lt; &gt; 가 &amp;lt; &amp;gt; 로 바뀌어 글자로만 표시됩니다.
            </p>
            <p v-else>{{ shown.evaluation.reason }}</p>
          </div>
        </article>

        <article v-if="result?.evaluation.success && view === 'vulnerable'" class="panel http-attack-result">
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">SIMULATED ATTACK RESULT</div>
              <h2>발생 가능한 공격 결과</h2>
            </div>
            <span class="detected">HTML 삽입 성공</span>
          </div>
          <p>{{ result.evaluation.simulated_impact }}</p>
        </article>

        <article v-if="progress?.solved && progress.code" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">CODE REVIEW</div><h2>취약한 코드와 안전한 코드</h2></div></div>
          <div class="lab-code-grid">
            <div><div class="lab-code-label lab-code-bad">취약한 코드 · vulnerable.py</div><pre class="lab-code">{{ progress.code.vulnerable }}</pre></div>
            <div><div class="lab-code-label lab-code-good">안전한 코드 · secure.py</div><pre class="lab-code">{{ progress.code.secure }}</pre></div>
          </div>
          <ul class="lab-defense"><li v-for="item in progress.defense" :key="item">{{ item }}</li></ul>
        </article>
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel">
          <div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div>
          <div class="info-item"><small>분류</small><b>HTML Injection</b></div>
          <div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> Reflected URL</b></div>
          <div class="info-item"><small>반사 위치</small><b>Host 헤더 · 요청 URI</b></div>
          <div class="info-item"><small>대상 페이지</small><b>{{ TARGET_PATH }}</b></div>
        </article>

        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <template v-if="progress">
            <p v-if="progress.solved">실습을 완료했습니다. 안전한 서버 응답과 코드 비교를 살펴보세요.</p>
            <ol v-if="progress.hints.length" class="lab-hints"><li v-for="hint in progress.hints" :key="hint">{{ hint }}</li></ol>
            <p v-if="!progress.solved && progress.next_hint_in">{{ progress.next_hint_in }}번 더 실패하면 다음 힌트가 공개됩니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <p v-else-if="!progress.solved && !progress.next_hint_in">모든 힌트가 공개되었습니다.</p>
            <div class="tip-divider"></div>
            <small>실패 {{ progress.failures }}회 · 힌트는 {{ progress.failures_per_hint }}번 실패할 때마다 하나씩 공개됩니다.</small>
          </template>
          <p v-else>요청을 보내면 진행 상황에 따라 힌트가 공개됩니다.</p>
        </article>

        <div class="safety-note">
          <span>ⓘ</span>
          <p>요청은 실제 네트워크로 나가지 않고 가상 서버가 처리합니다. 응답은 스크립트·폼 제출이 차단된 격리 프레임에서만 렌더링됩니다.</p>
        </div>
      </aside>
    </div>
  </div>
</template>
