<script setup>
import { computed, onMounted, ref } from 'vue'
// 패널·탭 등 실습 페이지 공통 레이아웃은 SQLi 화면의 스타일을 재사용한다.
import '../sqli/sqli.css'
import '../lab-common.css'
import './param_tampering.css'

const API = '/api/lessons/param_tampering'

const activeSection = ref('intro')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

const ORDER_PATH = `${API}/order`

const products = ref([])
const productId = ref(3)
const quantity = ref(1)
const interceptOn = ref(false)
const intercepted = ref(null) // 서버로 가기 전에 멈춘 요청: { original, body }
const dropped = ref(false)
const lastSent = ref(null) // 서버가 실제로 받은 요청: { body, tampered }
const loading = ref(false)
const error = ref('')
const result = ref(null)
const secureResult = ref(null)
const progress = ref(null)

const selected = computed(() => products.value.find((p) => p.id === productId.value))

// 브라우저(프론트엔드 코드)가 화면 값으로 만드는 원래 요청 본문.
function browserBody() {
  return JSON.stringify({ product_id: selected.value.id, quantity: quantity.value, price: selected.value.price })
}

// 프록시 도구의 Intercept 화면처럼 보여 줄 요청 줄과 헤더.
const interceptHead = computed(() => {
  if (!intercepted.value) return ''
  const length = new TextEncoder().encode(intercepted.value.body).length
  return [
    `POST ${ORDER_PATH} HTTP/1.1`,
    `Host: ${window.location.host}`,
    'Accept: */*',
    'Content-Type: application/json',
    `Content-Length: ${length}`,
    `Origin: ${window.location.origin}`,
    `Referer: ${window.location.href}`,
  ].join('\n')
})

async function readJson(response) {
  try { return await response.json() } catch { return null }
}

async function loadInitial() {
  try {
    const [productRes, progressRes] = await Promise.all([fetch(`${API}/products`), fetch(`${API}/progress`)])
    const productBody = await readJson(productRes)
    const progressBody = await readJson(progressRes)
    if (!productRes.ok || !productBody?.ok) throw new Error(productBody?.error?.message || '도서 목록을 불러오지 못했습니다.')
    products.value = productBody.data.rows
    if (progressBody?.ok) progress.value = progressBody.data.progress
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  }
}

// 본문은 가로채기 창에서 고친 문자열 그대로 보낸다 (형식이 깨져도 서버의 오류 응답을 볼 수 있게).
async function post(path, rawBody) {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: rawBody,
  })
  const body = await readJson(response)
  if (!body) throw new Error('서버 응답을 해석하지 못했습니다.')
  if (body.progress) progress.value = body.progress
  return body
}

// "주문하기": 가로채기가 꺼져 있으면 바로 전송, 켜져 있으면 서버로 가기 전에 멈춘다.
function placeOrder() {
  if (!selected.value) return
  const body = browserBody()
  dropped.value = false
  if (interceptOn.value) {
    intercepted.value = { original: body, body }
    return
  }
  submit(body, body)
}

function forward() {
  const { original, body } = intercepted.value
  intercepted.value = null
  submit(body, original)
}

function drop() {
  intercepted.value = null
  dropped.value = true
}

async function submit(body, original) {
  loading.value = true
  error.value = ''
  secureResult.value = null
  try {
    result.value = await post(ORDER_PATH, body)
    lastSent.value = { body, tampered: body !== original }
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}

async function runSecure() {
  if (!lastSent.value) return
  loading.value = true
  error.value = ''
  try {
    secureResult.value = await post(`${API}/secure/order`, lastSent.value.body)
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}

function won(value) { return `₩${Number(value).toLocaleString()}` }

onMounted(loadInitial)
</script>

<template>
  <div class="content lab-content lab-page">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> PARAMETER TAMPERING</div><h1>파라미터 변조 · 가격 조작</h1><p>주문 요청에 포함된 가격 값을 서버가 그대로 믿을 때 어떤 일이 생기는지 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="item in sections" :key="item.id" class="lesson-tab" :class="{ selected: activeSection === item.id }" @click="activeSection = item.id">
        <span>{{ item.number }}</span>{{ item.label }}
      </button>
    </nav>

    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">01 · OVERVIEW</div><h2>파라미터 변조(Parameter Tampering)란?</h2><p>파라미터 변조는 <strong>클라이언트가 서버로 보내는 값을 사용자가 임의로 바꿔</strong> 서버의 처리 결과를 조작하는 공격입니다.<br />여기서 파라미터는 URL 쿼리스트링뿐 아니라 폼 값, JSON 요청 본문, 쿠키, HTTP 헤더처럼 <strong>서버로 전달되는 모든 값</strong>을 말합니다.</p><p>브라우저 화면은 사용자의 컴퓨터에서 동작하므로 결국 사용자가 통제합니다.<br />화면에서 가격 입력창을 비활성화하거나 숨겨 두어도, 요청이 브라우저를 떠나 서버에 도착하기 전까지 <strong>사용자는 그 값을 얼마든지 바꿀 수 있습니다</strong>.<br />서버가 이 값을 다시 확인하지 않고 그대로 사용하면 <strong>가격, 수량, 권한 같은 중요한 결정이 공격자 손에 넘어갑니다</strong>.</p><p>이 실습에서는 도서 주문 요청에 들어 있는 가격 값을 바꿔, 정가보다 적은 금액으로 주문이 완료되는 과정을 확인합니다.</p></article>

      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>TARGET</span><h3>변조 가능한 파라미터 위치</h3></div>
        <div class="cause-row"><span class="cause-number">1</span><div><h3>URL 쿼리스트링</h3><p>주소창에 그대로 보이는 값입니다. <strong>주소를 고치는 것만으로 변조됩니다</strong>.</p><code>GET /order?product_id=3&amp;price=10000</code></div></div>
        <div class="cause-row"><span class="cause-number">2</span><div><h3>폼 값과 hidden 필드</h3><p>전통적인 쇼핑몰은 화면에 보이지 않는 hidden 필드에 가격을 담아 보내기도 했습니다. <strong>화면에 안 보일 뿐, 요청에는 그대로 실립니다</strong>.</p><code>&lt;input type="hidden" name="price" value="10000"&gt;</code></div></div>
        <div class="cause-row"><span class="cause-number">3</span><div><h3>JSON 요청 본문</h3><p>Vue, React 같은 SPA는 주문 정보를 JSON으로 보냅니다. <strong>이 실습이 다루는 형태입니다</strong>.</p><code>POST /order  {"product_id": 3, "quantity": 1, "price": 10000}</code></div></div>
        <div class="cause-row"><span class="cause-number">4</span><div><h3>쿠키와 헤더</h3><p>회원 등급이나 사용자 식별값을 쿠키나 헤더에 담아 <strong>서버가 그대로 믿는 경우</strong>입니다.</p><code>Cookie: role=user  →  role=admin</code></div></div>
      </article>

      <div class="reading-cards">
        <article class="panel reading-card"><span class="reading-card-icon">⇄</span><h3>공격자는 어떻게 값을 바꾸나요?</h3><p><b>프록시 도구:</b> Burp Suite, OWASP ZAP으로 브라우저와 서버 사이의 요청을 가로채 값을 고친 뒤 보냅니다. 가장 일반적인 방법입니다.<br /><b>개발자 도구:</b> Network 탭에서 요청을 복사해 다시 보내거나, Elements 탭에서 disabled·hidden 속성을 직접 고칩니다.<br /><b>직접 요청:</b> API 형식만 알면 curl, Postman으로 브라우저 없이 요청을 만듭니다.</p></article>
        <article class="panel reading-card"><span class="reading-card-icon">₩</span><h3>어떤 피해가 생기나요?</h3><p><b>금액 조작:</b> 가격을 1원으로 바꾸거나, 수량을 음수로 보내 환불액을 부풀립니다.<br /><b>혜택 조작:</b> 할인율, 쿠폰, 포인트 사용액을 임의로 정합니다.<br /><b>권한 상승:</b> 회원 등급이나 role 값을 관리자로 바꿉니다.<br /><b>타인 정보 접근:</b> user_id, order_id를 바꿔 다른 사람의 주문을 조회합니다(IDOR).</p></article>
      </div>
    </section>

    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">02 · ROOT CAUSE</div><h2>서버가 클라이언트가 보낸 값을 검증 없이 믿는 것이 원인입니다.</h2><p>화면에서 값을 수정하지 못하게 막는 것은 <strong>사용자 편의를 위한 장치일 뿐 보안 장치가 아닙니다</strong>.<br />보안상 중요한 판단은 <strong>반드시 서버가, 서버가 가진 데이터로</strong> 해야 합니다.</p><p>이 실습의 주문 API는 상품 번호와 수량뿐 아니라 가격까지 요청 본문으로 받습니다.<br />그리고 결제 금액을 계산할 때 <strong>DB에 저장된 정가 대신 요청에 담긴 가격을 그대로 사용합니다</strong>.</p></article>

      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row"><span class="cause-number">A</span><div><h3>서버가 정할 값을 클라이언트에게서 받음</h3><p>가격, 할인율, 권한처럼 서버가 이미 알고 있거나 서버가 결정해야 하는 값을 요청 파라미터로 받습니다. 받은 값을 그대로 계산에 쓰면 <strong>클라이언트가 결과를 정하게 됩니다</strong>.</p><code>total = payload["price"] * quantity</code></div></div>
        <div class="cause-row"><span class="cause-number">B</span><div><h3>클라이언트 측 제어를 보안 장치로 착각</h3><p>disabled 입력창, hidden 필드, 자바스크립트 입력 검증, 버튼 숨기기는 모두 사용자 브라우저에서 동작합니다. 사용자가 끄거나 우회할 수 있으므로 <strong>서버 검증을 대신할 수 없습니다</strong>.</p></div></div>
        <div class="cause-row"><span class="cause-number">C</span><div><h3>서버 측 검증 누락</h3><p>수량이 허용 범위인지, 음수는 아닌지, 요청한 사용자가 해당 주문이나 쿠폰을 쓸 권한이 있는지를 서버에서 확인하지 않으면 다른 값으로도 같은 문제가 생깁니다.</p></div></div>
      </article>

      <article class="panel flow-panel">
        <div class="lesson-block-title"><span>ATTACK</span><h3>공격 방법 (가격 변조)</h3></div>
        <div class="flow-step"><span>1</span><div><b>화면에서 주문</b><p>사용자가 도서와 수량을 고르고 주문 버튼을 누릅니다. 가격 입력창은 비활성화되어 있어 화면에서는 바꿀 수 없습니다.</p></div><i>↓</i></div>
        <div class="flow-step"><span>2</span><div><b>브라우저가 요청 생성</b><p>프론트엔드 코드가 화면에 표시된 가격을 요청 본문에 담습니다.</p><code>{"product_id": 3, "quantity": 1, "price": 10000}</code></div><i>↓</i></div>
        <div class="flow-step"><span>3</span><div><b>전송 도중 변조 (공격 지점)</b><p>요청은 이미 화면을 떠났으므로 <strong>화면의 제약이 적용되지 않습니다</strong>. 공격자는 프록시 도구로 요청을 가로채 가격을 바꿉니다.</p><code>{"product_id": 3, "quantity": 1, "price": 1}</code></div><i>↓</i></div>
        <div class="flow-step"><span>4</span><div><b>서버가 그대로 사용</b><p>서버는 받은 price로 결제 금액을 계산하고 주문을 완료합니다. <strong>10,000원짜리 책이 1원에 팔립니다</strong>.</p></div></div>
      </article>

    </section>

    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel scenario-panel"><div class="panel-title"><span class="panel-icon target-icon">▤</span><div><h2>시나리오</h2><p>온라인 서점에서 도서를 주문하려 합니다. 주문 화면의 가격 칸은 잠겨 있어 바꿀 수 없습니다.</p></div></div><p class="scenario-text">주문하기를 누르면 브라우저가 도서 번호·수량과 함께 화면에 보이는 가격까지 서버로 보낸다는 사실을 알게 되었습니다.<br />화면은 막혀 있어도, 프록시 도구로 브라우저를 떠난 요청을 붙잡으면 요청 본문의 값을 직접 고칠 수 있습니다.<br />서버가 요청에 담긴 가격을 그대로 믿는다면, 정가보다 훨씬 싼 금액으로 결제가 끝나게 됩니다.</p></article>

        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>화면에서는 바꿀 수 없는 가격을, 서버로 가는 요청을 가로채 바꿔 보세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>가로채기 없이 주문해 정상 결제 금액을 확인합니다.</p></div><div><span>02</span><p>요청 가로채기를 켜고 주문해 요청 원문을 붙잡습니다.</p></div><div><span>03</span><p>결제 금액을 정하는 값을 고쳐 Forward 합니다.</p></div></div></article>

        <article class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>도서 주문</h2></div><span class="method-pill">POST</span></div>
          <p class="exercise-description">주문하기를 누르면 브라우저가 주문 정보를 JSON으로 만들어 <code>{{ ORDER_PATH }}</code>로 보냅니다.</p>
          <form @submit.prevent="placeOrder">
            <div class="pt-form-grid">
              <div><label for="pt-product">도서</label><select id="pt-product" v-model.number="productId" class="pt-input" :disabled="!!intercepted"><option v-for="p in products" :key="p.id" :value="p.id">{{ p.title }}</option></select></div>
              <div><label for="pt-quantity">수량</label><input id="pt-quantity" v-model.number="quantity" class="pt-input" type="number" min="1" max="10" :disabled="!!intercepted" /></div>
              <div><label for="pt-price">가격 (수정 불가)</label><input id="pt-price" class="pt-input" :value="selected ? won(selected.price) : ''" disabled /></div>
            </div>
            <div class="pt-order-bar">
              <label class="pt-switch" :class="{ on: interceptOn }">
                <input v-model="interceptOn" type="checkbox" :disabled="!!intercepted" />
                <span class="pt-switch-track" aria-hidden="true"></span>
                <span class="pt-switch-copy"><b>요청 가로채기 {{ interceptOn ? 'ON' : 'OFF' }}</b><small>프록시 도구처럼, 요청이 서버로 가기 전에 멈춥니다.</small></span>
              </label>
              <button class="run-button pt-run" :class="{ busy: loading }" :disabled="loading || !selected || !!intercepted" :aria-busy="loading"><span class="run-label run-idle" :aria-hidden="loading">주문하기 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!loading">요청 중…</span></button>
            </div>
            <div class="hint-row"><span>💡</span><span>화면에서는 가격을 바꿀 수 없습니다. 그렇다면 브라우저를 떠난 요청은 어떨까요?</span></div>
          </form>
        </article>

        <article v-if="intercepted" class="pt-proxy" aria-live="polite">
          <div class="pt-proxy-bar"><span class="pt-proxy-title">⏸ Proxy · Intercept</span><span class="pt-proxy-state">Intercept is on</span></div>
          <p class="pt-proxy-note">요청이 서버로 가기 전에 멈췄습니다. 아직 서버는 이 요청을 받지 못했습니다. 요청 본문을 고친 뒤 <b>Forward</b>를 누르면 고친 그대로 서버에 전달되고, <b>Drop</b>을 누르면 요청이 버려집니다.</p>
          <pre class="pt-proxy-head">{{ interceptHead }}</pre>
          <label for="pt-proxy-body" class="pt-proxy-label">Request body · 수정 가능</label>
          <textarea id="pt-proxy-body" v-model="intercepted.body" class="pt-proxy-body" spellcheck="false" rows="3"></textarea>
          <div class="pt-proxy-actions">
            <button type="button" class="pt-proxy-reset" :disabled="intercepted.body === intercepted.original" @click="intercepted.body = intercepted.original">원래대로</button>
            <button type="button" class="pt-proxy-drop" @click="drop">Drop</button>
            <button type="button" class="pt-proxy-forward" @click="forward">Forward →</button>
          </div>
        </article>
        <div v-if="dropped" class="alert pt-dropped">요청을 버렸습니다(Drop). 서버에는 아무 요청도 전달되지 않았습니다.</div>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <article v-if="result" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading">
          <div class="response-heading"><div><div class="eyebrow muted">SERVER RESPONSE</div><h2>주문 결과</h2></div><span class="response-status" :class="{ 'lab-status-error': !result.ok }"><i></i> {{ result.ok ? '200 OK' : '400 Bad Request' }}</span></div>
          <template v-if="result.ok">
            <div class="result-summary">{{ result.data.message }}</div>
            <div class="product-list"><div class="product-row"><span class="product-avatar">{{ result.data.order.title.slice(0, 1) }}</span><span class="product-name"><b>{{ result.data.order.title }}</b><small>단가 {{ won(result.data.order.unit_price) }} × {{ result.data.order.quantity }}권</small></span><span class="product-price">{{ won(result.data.order.total_price) }}</span></div></div>
          </template>
          <div v-else class="result-summary">{{ result.error.message }}</div>
          <div v-if="lastSent" class="pt-sent"><div class="pt-sent-head"><small>서버가 받은 요청 본문</small><span v-if="lastSent.tampered" class="pt-tampered">가로채서 수정됨</span><span v-else class="pt-untouched">브라우저가 보낸 그대로</span></div><code>{{ lastSent.body }}</code></div>
          <div class="lab-verdict" :class="result.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'"><b>{{ result.evaluation.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b><p>{{ result.evaluation.reason }}</p></div>
        </article>

        <article v-if="progress?.solved" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">CODE REVIEW</div><h2>취약한 코드와 안전한 코드</h2></div></div>
          <div class="lab-code-grid">
            <div><div class="lab-code-label lab-code-bad">취약한 코드 · vulnerable.py</div><pre class="lab-code">{{ progress.code.vulnerable }}</pre></div>
            <div><div class="lab-code-label lab-code-good">안전한 코드 · secure.py</div><pre class="lab-code">{{ progress.code.secure }}</pre></div>
          </div>
          <ul class="lab-defense"><li v-for="item in progress.defense" :key="item">{{ item }}</li></ul>
          <div class="lab-actions"><button type="button" class="run-button lab-secure-run" :disabled="loading || !lastSent" @click="runSecure">같은 요청을 안전한 코드로 보내기 →</button></div>
          <div v-if="secureResult" class="response-explain">
            <template v-if="secureResult.ok">안전한 서버는 요청의 price를 무시하고 정가로 계산했습니다: 단가 {{ won(secureResult.data.order.unit_price) }} × {{ secureResult.data.order.quantity }}권 = <b>{{ won(secureResult.data.order.total_price) }}</b></template>
            <template v-else>{{ secureResult.error.message }}</template>
          </div>
        </article>
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>Business Logic · 입력값 신뢰</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">POST</span> JSON 본문</b></div><div class="info-item"><small>대상 기능</small><b>도서 주문 · books</b></div></article>
        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <template v-if="progress">
            <p v-if="progress.solved">실습을 완료했습니다. 아래에서 코드를 비교해 보세요.</p>
            <ol v-if="progress.hints.length" class="lab-hints"><li v-for="hint in progress.hints" :key="hint">{{ hint }}</li></ol>
            <p v-if="!progress.solved && progress.next_hint_in">{{ progress.next_hint_in }}번 더 실패하면 다음 힌트가 공개됩니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <p v-else-if="!progress.solved && !progress.next_hint_in">모든 힌트가 공개되었습니다.</p>
            <div class="tip-divider"></div><small>실패 {{ progress.failures }}회 · 힌트는 {{ progress.failures_per_hint }}번 실패할 때마다 하나씩 공개됩니다.</small>
          </template>
          <p v-else>주문 요청을 보내면 진행 상황에 따라 힌트가 공개됩니다.</p>
        </article>
        <div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육 환경에서만 사용하세요.</p></div>
      </aside>
    </div>
  </div>
</template>
