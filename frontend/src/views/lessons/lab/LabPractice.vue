<script setup>
import { computed, onMounted, reactive, ref } from 'vue'

const props = defineProps({
  slug: { type: String, required: true },
  practice: { type: Object, required: true },
})

const request = props.practice.request

// 시나리오 문구의 **굵게** 표시만 지원합니다. HTML은 먼저 이스케이프하므로 다른 태그는 글자 그대로 보입니다.
function rich(text) {
  const escaped = String(text ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  return escaped.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
}
const COLUMN_LABELS = { id: '번호', name: '도서명', author: '저자', price: '정가' }
// 미리보기는 스크립트, 외부 요청, 폼 전송, 새 창을 모두 막은 격리된 영역에서만 렌더링합니다.
const PREVIEW_HEAD =
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:">' +
  '<base target="_blank"><style>body{font:14px/1.7 sans-serif;margin:14px;color:#222}</style>'

const values = reactive({})
for (const field of request.fields ?? []) values[field.name] = field.default ?? ''
const urlText = ref(request.path)
const bodyText = ref(request.body === undefined ? '' : JSON.stringify(request.body, null, 2))

const loading = ref(false)
const error = ref('')
const result = ref(null)
const progress = ref({
  failures: 0,
  solved: false,
  hints: [],
  hints_total: 0,
  failures_until_next_hint: null,
  code: null,
})
const reference = ref(null)

async function readJson(url) {
  const response = await fetch(url)
  const body = await response.json().catch(() => null)
  return { status: response.status, body }
}

onMounted(async () => {
  try {
    const { body } = await readJson(`/api/labs/${props.slug}/state`)
    if (body?.ok) progress.value = body.data
  } catch {
    // 진행 상태를 못 불러와도 실습은 계속할 수 있습니다.
  }
  if (props.practice.reference) {
    try {
      const { body } = await readJson(props.practice.reference.path)
      if (body?.ok) reference.value = body.data.rows
    } catch {
      reference.value = null
    }
  }
})

const previewLine = computed(() => {
  if (request.mode === 'query') {
    const qs = new URLSearchParams({ ...values }).toString()
    return request.path + (qs ? `?${qs}` : '')
  }
  if (request.mode === 'url') return urlText.value
  return request.path
})

function buildRequest() {
  if (request.mode === 'query') {
    const qs = new URLSearchParams({ ...values }).toString()
    return { method: request.method, url: request.path + (qs ? `?${qs}` : '') }
  }
  if (request.mode === 'fields-json') {
    return { method: request.method, url: request.path, body: JSON.stringify({ ...values }) }
  }
  if (request.mode === 'json') {
    try {
      JSON.parse(bodyText.value)
    } catch {
      error.value = '요청 본문이 올바른 JSON 형식이 아니에요. 따옴표와 쉼표를 확인해 주세요.'
      return null
    }
    return { method: request.method, url: request.path, body: bodyText.value }
  }
  // mode === 'url': 이 실습의 API 경로 밖으로는 보내지 못하게 막습니다.
  try {
    const target = new URL(urlText.value.trim(), window.location.origin)
    if (target.origin === window.location.origin && target.pathname.startsWith(request.prefix)) {
      return { method: request.method, url: target.pathname + target.search }
    }
  } catch {
    // 아래 오류 메시지로 처리합니다.
  }
  error.value = `요청 주소는 ${request.prefix} 로 시작해야 해요.`
  return null
}

async function run() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    const built = buildRequest()
    if (!built) return
    const init = { method: built.method, headers: { Accept: 'application/json' } }
    if (built.body !== undefined) {
      init.headers['Content-Type'] = 'application/json'
      init.body = built.body
    }
    const response = await fetch(built.url, init)
    const raw = await response.text()
    let payload = null
    try {
      payload = JSON.parse(raw)
    } catch {
      payload = null
    }
    result.value = { status: response.status, payload, raw, method: built.method, url: built.url }
    if (payload?.progress) progress.value = payload.progress
  } catch {
    error.value = '서버에 연결할 수 없습니다. 백엔드와 데이터베이스 연결을 확인해 주세요.'
  } finally {
    loading.value = false
  }
}

const evaluation = computed(() => result.value?.payload?.evaluation ?? null)
const errorMessage = computed(() => (evaluation.value ? '' : (result.value?.payload?.error?.message ?? '')))
const bodyView = computed(() => {
  if (!result.value) return ''
  const { payload, raw } = result.value
  return payload !== null && payload !== undefined ? JSON.stringify(payload, null, 2) : raw || '(빈 응답)'
})
const previewDoc = computed(() => {
  const markup = result.value?.payload?.data?.html
  return typeof markup === 'string' ? PREVIEW_HEAD + markup : null
})
const statusOk = computed(() => (result.value?.status ?? 0) < 400)
const referenceColumns = computed(() => (reference.value?.length ? Object.keys(reference.value[0]) : []))
const cell = (key, value) => (key === 'price' && typeof value === 'number' ? `${value.toLocaleString()}원` : String(value))
</script>

<template>
  <div class="lab-grid">
    <div class="lab-main">
      <article v-if="practice.scenario" class="panel scenario-panel">
        <div class="panel-title"><span class="panel-icon target-icon">▤</span><div><h2>시나리오</h2><p>{{ practice.scenario.title }}</p></div></div>
        <div class="scenario-body">
          <p v-for="(paragraph, i) in practice.scenario.paragraphs" :key="i" v-html="rich(paragraph)"></p>
        </div>
        <dl v-if="practice.scenario.items" class="scenario-list">
          <div v-for="item in practice.scenario.items" :key="item.label"><dt>{{ item.label }}</dt><dd>{{ item.text }}</dd></div>
        </dl>
        <p v-if="practice.scenario.notice" class="scenario-notice">{{ practice.scenario.notice }}</p>
      </article>

      <article class="panel objective-panel">
        <div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>{{ practice.goal }}</p></div></div>
        <div class="objective-steps">
          <div v-for="(step, i) in practice.steps" :key="i"><span>{{ String(i + 1).padStart(2, '0') }}</span><p>{{ step }}</p></div>
        </div>
      </article>

      <article v-if="reference && reference.length" class="panel reference-panel">
        <div class="eyebrow muted">REFERENCE</div>
        <h2 class="reference-title">{{ practice.reference.title }}</h2>
        <div class="table-scroll">
          <table class="ref-table">
            <thead><tr><th v-for="key in referenceColumns" :key="key" scope="col">{{ practice.reference.labels?.[key] ?? COLUMN_LABELS[key] ?? key }}</th></tr></thead>
            <tbody>
              <tr v-for="(row, i) in reference" :key="i"><td v-for="key in referenceColumns" :key="key">{{ cell(key, row[key]) }}</td></tr>
            </tbody>
          </table>
        </div>
      </article>

      <article class="panel exercise-panel">
        <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>{{ practice.title }}</h2></div><span class="method-pill">{{ request.method }}</span></div>
        <p class="exercise-description">{{ practice.description }}</p>
        <form @submit.prevent="run">
          <template v-if="request.mode === 'query' || request.mode === 'fields-json'">
            <div v-for="field in request.fields" :key="field.name" class="lab-field">
              <label :for="`field-${field.name}`">{{ field.label }}</label>
              <input
                :id="`field-${field.name}`"
                v-model="values[field.name]"
                :type="field.type || 'text'"
                :placeholder="field.placeholder"
                autocomplete="off"
                spellcheck="false"
              />
            </div>
          </template>
          <div v-else-if="request.mode === 'url'" class="lab-field">
            <label for="field-url">요청 주소</label>
            <input id="field-url" v-model="urlText" class="mono-input" type="text" autocomplete="off" spellcheck="false" />
          </div>
          <div v-else class="lab-field">
            <label for="field-body">요청 본문 (JSON)</label>
            <textarea id="field-body" v-model="bodyText" class="mono-input" rows="6" autocomplete="off" spellcheck="false"></textarea>
          </div>
          <div class="lab-actions">
            <button class="run-button" :class="{ busy: loading }" :disabled="loading" :aria-busy="loading">
              <span class="run-label run-idle" :aria-hidden="loading">요청 보내기 <span class="run-arrow">→</span></span>
              <span class="run-label run-busy" :aria-hidden="!loading">요청 중…</span>
            </button>
          </div>
        </form>
        <div class="request-preview"><div class="preview-label">요청 미리보기</div><code><span>{{ request.method }}</span> {{ previewLine }}</code></div>
      </article>

      <div v-if="error" class="alert error-alert">{{ error }}</div>

      <article v-if="result" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading">
        <div class="response-heading">
          <div><div class="eyebrow muted">SERVER RESPONSE</div><h2>서버 응답</h2></div>
          <span class="response-status" :class="{ 'status-error': !statusOk }"><i></i> HTTP {{ result.status }}</span>
        </div>
        <div class="result-line">{{ result.method }} {{ result.url }}</div>

        <div v-if="evaluation" class="judge-box" :class="evaluation.success ? 'judge-success' : 'judge-pending'" role="status">
          <b>{{ evaluation.success ? '실습 목표를 달성했어요' : '아직 목표를 달성하지 못했어요' }}</b>
          <p>{{ evaluation.reason }}</p>
        </div>
        <div v-else-if="errorMessage" class="judge-box judge-error" role="alert"><b>요청을 처리하지 못했어요</b><p>{{ errorMessage }}</p></div>

        <template v-if="previewDoc !== null">
          <div class="block-label">미리보기 (스크립트와 외부 요청이 차단된 격리 영역)</div>
          <iframe class="preview-frame" sandbox="" referrerpolicy="no-referrer" :srcdoc="previewDoc" title="응답 HTML 미리보기"></iframe>
        </template>

        <div class="block-label">응답 원문</div>
        <pre class="code-block"><code>{{ bodyView }}</code></pre>
      </article>

      <article v-if="progress.solved && progress.code" class="panel compare-panel">
        <div class="eyebrow muted">SECURE CODE</div>
        <h2 class="reference-title">취약한 코드와 안전한 코드 비교</h2>
        <p class="compare-note">{{ progress.code.note }}</p>
        <div class="compare-grid">
          <figure class="compare-pane compare-bad"><figcaption>취약한 코드</figcaption><pre class="code-block"><code>{{ progress.code.vulnerable }}</code></pre></figure>
          <figure class="compare-pane compare-good"><figcaption>안전한 코드</figcaption><pre class="code-block"><code>{{ progress.code.secure }}</code></pre></figure>
        </div>
        <ul class="defense-list"><li v-for="(item, i) in progress.code.defense" :key="i">{{ item }}</li></ul>
      </article>
    </div>

    <aside class="lab-aside">
      <article class="panel info-panel">
        <div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div>
        <div class="info-item"><small>분류</small><b>{{ practice.info.category }}</b></div>
        <div class="info-item"><small>요청 방식</small><b><span class="method-dot">{{ request.method }}</span> HTTP {{ request.method }}</b></div>
        <div class="info-item"><small>대상 기능</small><b>{{ practice.info.target }}</b></div>
      </article>
      <article class="panel tip-panel">
        <div class="tip-heading"><span>✦</span> 학습 힌트</div>
        <p>{{ practice.tip }}</p>
        <div class="tip-divider"></div>
        <ol v-if="progress.hints.length" class="hint-list">
          <li v-for="(hint, i) in progress.hints" :key="i">{{ hint }}</li>
        </ol>
        <small class="hint-status">
          실패 {{ progress.failures }}회 ·
          <template v-if="progress.failures_until_next_hint !== null">{{ progress.failures_until_next_hint }}번 더 실패하면 다음 힌트가 열려요.</template>
          <template v-else>준비된 힌트를 모두 열었어요.</template>
        </small>
      </article>
      <div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육 환경에서만 사용하세요.</p></div>
    </aside>
  </div>
</template>
