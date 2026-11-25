<script setup>
import { computed, onMounted, ref } from 'vue'
import { loadJson, peekJson } from '../lessonCache.js'
import '../sqli/sqli.css'
import '../lab-common.css'

defineProps({ page: String })
defineEmits(['navigate'])

const base = '/api/lessons/docker_volume'
// Same ids/titles as manifest.json; used so the tabs render before the lesson data arrives.
const DEFAULT_TABS = [
  { id: 'intro', title: '취약점 소개' },
  { id: 'cause', title: '발생 원인' },
  { id: 'lab', title: '실습' },
]

// Render straight from the prefetched lesson data when it is already here (no flash).
const cached = peekJson(base)
const lesson = ref(cached?.ok ? cached.body?.data ?? null : null)
const tabs = computed(() => lesson.value?.manifest?.pages ?? DEFAULT_TABS)
const loadError = ref('')

const query = ref('예매')
const scope = ref('public')
const rows = ref([])
const sent = ref('')
const result = ref(null)
const status = ref(0)
const error = ref('')
const busy = ref(false)

async function load() {
  loadError.value = ''
  try {
    const { ok, body } = await loadJson(base)
    if (!ok || !body?.data) throw new Error()
    lesson.value = body.data
  } catch { loadError.value = '실습 정보를 불러오지 못했습니다.' }
}
onMounted(() => { if (!lesson.value) load() })

async function run(url, searching) {
  busy.value = true
  error.value = ''
  if (searching) rows.value = []
  sent.value = url
  try {
    const r = await fetch(url)
    status.value = r.status
    result.value = await r.json()
    if (searching && r.ok) rows.value = result.value.data.rows
  } catch {
    result.value = null
    error.value = '서버 연결을 확인한 뒤 다시 시도하세요.'
  } finally { busy.value = false }
}
function search() {
  const params = new URLSearchParams({ q: query.value, scope: scope.value })
  run(base + '/search?' + params, true)
}
</script>

<template>
  <div class="content lab-content lab-page">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> DOCKER VOLUME</div><h1>Docker 볼륨 백업 노출</h1><p>공개 자료실에서 가상 정산 백업의 열람 범위와 실제 응답을 비교합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="(tab, i) in tabs" :key="tab.id" class="lesson-tab" :class="{ selected: page === tab.id }" @click="$emit('navigate', '/lessons/docker_volume/' + tab.id, { scroll: false })"><span>0{{ i + 1 }}</span>{{ tab.title }}</button>
    </nav>
    <div v-if="loadError && page !== 'lab'" class="alert error-alert" role="alert">{{ loadError }} <button type="button" class="text-button" @click="load">다시 시도</button></div>

    <section v-if="page === 'intro'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">01 · OVERVIEW</div><h2>Docker 볼륨 백업 노출이란?</h2><p>컨테이너가 읽을 수 있는 백업 문서가 공개 자료실의 검색 결과에 섞이면 일반 방문자도 운영팀 자료를 읽을 수 있습니다.</p><p v-if="lesson">{{ lesson.content.intro }}</p></article>
      <div class="reading-cards">
        <article class="panel reading-card"><span class="reading-card-icon" aria-hidden="true">⌕</span><h3>무엇이 노출될 수 있나요?</h3><p>이 사례에서는 운영팀 전용 가상 정산 백업의 제목과 본문이 응답에 포함될 수 있습니다.</p></article>
        <article class="panel reading-card"><span class="reading-card-icon" aria-hidden="true">↗</span><h3>왜 알아야 하나요?</h3><p>볼륨을 읽기 전용으로 연결해도 서비스는 문서를 읽을 수 있습니다. 검색 결과와 문서 상세 화면에서 각각 열람 범위를 확인해야 합니다.</p></article>
      </div>
    </section>

    <section v-else-if="page === 'cause'" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">02 · ROOT CAUSE</div><h2>공개 자료실이 백업까지 읽을 수 있습니다</h2><p v-if="lesson">{{ lesson.content.cause }}</p></article>
      <article class="panel cause-panel">
        <div class="cause-row"><span class="cause-number">A</span><div><h3>서비스에 연결된 자료 범위</h3><p>공개 자료를 제공하는 서비스에 백업까지 연결하면 서비스가 읽을 수 있는 문서가 늘어납니다.</p></div></div>
        <div class="cause-row"><span class="cause-number">B</span><div><h3>열람 권한 확인 누락</h3><p>화면에 표시된 자료 구분만으로는 방문자의 권한을 확인할 수 없습니다.</p></div></div>
      </article>
    </section>

    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>공개 범위와 실제 응답을 비교하세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>공개 안내문을 확인합니다.</p></div><div><span>02</span><p>자료의 공개 범위를 읽습니다.</p></div><div><span>03</span><p>응답 본문과 열람 대상을 비교합니다.</p></div></div></article>

        <article class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>공개 자료실</h2></div><span class="method-pill">GET</span></div>
          <p class="exercise-description">일반 방문자로 공개 안내문을 검색하세요. 문서에서 단서를 찾으면 요청의 자료 범위를 직접 편집해 다시 검색하세요. 모든 문서는 실습용 예시입니다.</p>
          <form @submit.prevent="search">
            <div class="lab-field-stack">
              <div><label for="dv-query">검색어 (q)</label><div class="input-row"><input id="dv-query" v-model="query" required maxlength="80" autocomplete="off" /></div></div>
              <div><label for="dv-scope">자료 범위 (scope)</label><div class="input-row"><input id="dv-scope" v-model="scope" required maxlength="40" autocomplete="off" /><button class="run-button" :class="{ busy }" :disabled="busy" :aria-busy="busy"><span class="run-label run-idle" :aria-hidden="busy">요청 보내기 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!busy">요청 중…</span></button></div></div>
            </div>
          </form>
          <div class="request-preview"><div class="preview-label">요청 미리보기</div><code><span>GET</span> {{ base }}/search?q={{ encodeURIComponent(query) }}&amp;scope={{ encodeURIComponent(scope) }}</code></div>
        </article>

        <div v-if="error" class="alert error-alert" role="alert">{{ error }}</div>

        <article v-if="rows.length" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">SEARCH RESULT</div><h2>검색 결과</h2></div><span class="response-status"><i></i> {{ rows.length }}건</span></div>
          <div class="result-summary">문서를 선택하면 상세 내용을 요청합니다.</div>
          <div class="product-list">
            <div v-for="row in rows" :key="row.id" class="product-row"><span class="product-avatar">{{ row.title.slice(0, 1) }}</span><span class="product-name"><b>{{ row.title }}</b><small>{{ row.label }}</small></span><button type="button" class="text-button" :disabled="busy" @click="run(base + '/exhibit/' + row.id, false)">열기</button></div>
          </div>
        </article>

        <article v-if="result" class="panel response-panel" :class="{ refreshing: busy }" :aria-busy="busy" aria-live="polite">
          <div class="response-heading"><div><div class="eyebrow muted">SERVER RESPONSE</div><h2>{{ result.ok && result.data.body ? result.data.title : '응답 결과' }}</h2></div><span class="response-status" :class="{ 'lab-status-error': !result.ok }"><i></i> HTTP {{ status }}</span></div>
          <div class="request-preview"><div class="preview-label">보낸 요청</div><code><span>GET</span> {{ sent }}</code></div>
          <template v-if="result.ok">
            <template v-if="result.data.body"><div class="result-summary">{{ result.data.label }}</div><pre class="lab-code">{{ result.data.body }}</pre></template>
            <div class="lab-verdict" :class="result.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'"><b>{{ result.evaluation.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b><p>{{ result.evaluation.reason }}</p></div>
          </template>
          <div v-else class="result-summary">{{ result.error.message }}</div>
          <details class="lab-raw"><summary>응답 본문</summary><pre class="lab-code">{{ JSON.stringify(result, null, 2) }}</pre></details>
        </article>
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>컨테이너 설정</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>공개 자료실</b></div></article>
        <article class="panel tip-panel"><div class="tip-heading"><span>✦</span> 학습 힌트</div><p>문서에 표시된 열람 대상과 현재 방문자 역할을 비교하세요.</p></article>
        <div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육 환경에서만 사용하세요.</p></div>
      </aside>
    </div>
  </div>
</template>
