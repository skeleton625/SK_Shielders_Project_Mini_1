<script setup>
import { computed, onMounted, ref } from 'vue'
import { loadJson, peekJson } from '../lessonCache.js'
import '../sqli/sqli.css'
import '../lab-common.css'
import LessonCodeReview from '../LessonCodeReview.vue'
import LessonScenario from '../LessonScenario.vue'

const progress = ref(null)
const solved = computed(() => progress.value?.solved === true)
const review = {
  source: `routes.py, vulnerable.py 발췌`,
  before: `# routes.py: 요청한 보관함을 사용하고 검색 이력으로 열람을 허용
return _search(search_example, True, "volume_results")
return _open_exhibit(key, read_exhibit, True, "volume_results")

# vulnerable.py: 보관함 또는 문서의 공개 여부를 검사하지 않음
entry = EXHIBITS.get(key)
if entry is None:
    return None
path = _fixture(entry)
if path is None:
    return None
body = path.read_text(encoding="utf-8").rstrip("\\n")`,
  after: `# secure.py: 일반 방문자의 허용 범위를 확인
PUBLIC_SCOPE = "public"

def search_documents(scope, query):
    if scope != PUBLIC_SCOPE:
        raise AccessDenied("Visitor cannot read this document scope")
    return vulnerable.search_example(scope, query)

def read_exhibit(key):
    entry = vulnerable.EXHIBITS.get(key)
    if entry is None or entry[0] != PUBLIC_SCOPE:
        return None
    return vulnerable.read_exhibit(key)`,
  defense: [
    '공개 서비스에 필요한 볼륨만 연결하면 서버 자체의 파일 접근 범위를 줄일 수 있습니다.',
    '읽기 전용 마운트는 파일 쓰기를 제한하는 설정이며 웹 방문자의 문서 열람 권한을 판단하지 않습니다.',
    '검색과 상세 열람에서 각각 방문자의 허용 범위를 확인합니다. 검색 이력만으로 열람 권한을 부여하지 않습니다.',
    '안전한 비교 API에서는 공개 문서는 정상적으로 반환되고, 내부 백업 검색 및 상세 열람은 실제 파일을 읽기 전에 차단됩니다.',
  ],
}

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
const busy = ref(true)

async function load() {
  loadError.value = ''
  try {
    const { ok, body } = await loadJson(base)
    if (!ok || !body?.data) throw new Error()
    lesson.value = body.data
  } catch { loadError.value = '실습 정보를 불러오지 못했습니다.' }
}
async function loadProgress() {
  try {
    const response = await fetch(base + '/progress', { cache: 'no-store' })
    const body = await response.json()
    if (!response.ok || !body.ok) throw new Error()
    progress.value = body.data.progress
  } catch {
    error.value = '진행 상태를 불러오지 못했습니다. 서버 연결을 확인하세요.'
  } finally {
    busy.value = false
  }
}
onMounted(() => {
  if (!lesson.value) load()
  loadProgress()
})

async function run(url, searching) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  if (searching) rows.value = []
  sent.value = url
  try {
    const r = await fetch(url, { cache: 'no-store' })
    status.value = r.status
    result.value = await r.json()
    if (result.value?.progress) progress.value = result.value.progress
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
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> BROKEN ACCESS CONTROL</div><h1>문서 접근 제어 누락</h1><p><b>Docker Volume 기반 접근 제어 누락</b></p><p>컨테이너의 파일 접근 권한과 방문자의 문서 열람 권한을 구분하고, 실제 Docker 볼륨의 자료가 검색 및 상세 응답에서 어떻게 노출되는지 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="(tab, i) in tabs" :key="tab.id" class="lesson-tab" :class="{ selected: page === tab.id }" @click="$emit('navigate', '/lessons/docker_volume/' + tab.id, { scroll: false })"><span>0{{ i + 1 }}</span>{{ tab.title }}</button>
    </nav>
    <div v-if="loadError && page !== 'lab'" class="alert error-alert" role="alert">{{ loadError }} <button type="button" class="text-button" @click="load">다시 시도</button></div>

    <section v-if="page === 'intro'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>문서 접근 제어 누락이란?</h2>
        <p>문서 접근 제어 누락은 서버가 사용자의 신원이나 역할에 따라 읽을 수 있는 자료의 범위를 제한하지 않아 비공개 문서가 노출되는 문제입니다. 자료실을 이용할 수 있는 권한과 그 안의 모든 문서를 열람할 수 있는 권한은 서로 다릅니다. 검색 결과를 만들 때와 선택한 문서를 열 때 각각 접근 권한을 확인해야 합니다.</p>
        <p>Docker 볼륨은 컨테이너가 삭제되거나 재생성되더라도 데이터를 유지할 수 있도록 컨테이너의 생명주기와 독립적으로 데이터를 관리하는 저장 방식입니다. 데이터베이스, 로그, 업무 자료 및 백업 파일 등을 저장하는 데 사용됩니다.</p>
        <p>공개 웹 서비스에 내부 업무 자료나 백업 볼륨까지 연결하면 서비스가 읽을 수 있는 데이터의 범위가 넓어집니다. 볼륨이 연결됐다는 이유만으로 인터넷에 파일이 공개되는 것은 아닙니다. 웹 애플리케이션이 파일을 읽고 반환하는 과정에서 사용자별 접근 권한 검사가 누락되어야 내부 자료가 외부에 노출됩니다.</p>
        <p v-if="lesson">{{ lesson.content.intro }}</p>
      </article>
      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon" aria-hidden="true">⌕</span>
          <h3>무엇이 노출될 수 있나요?</h3>
          <p>백업 파일에는 고객 정보, 거래 내역, 매출 및 정산 정보, 데이터베이스 사본, 서비스 설정 정보 등이 포함될 수 있습니다. 여러 종류의 정보가 하나의 백업에 집중될 수 있기 때문에 유출의 영향도 커질 수 있습니다. 이 실습에서는 내부 정산 문서의 제목과 분류, 상영일별 예매 건수 및 정산 예정액이 노출될 수 있습니다.</p>
        </article>
        <article class="panel reading-card">
          <span class="reading-card-icon" aria-hidden="true">↗</span>
          <h3>왜 알아야 하나요?</h3>
          <p>Docker 볼륨의 읽기 전용 마운트(<code>:ro</code>)는 해당 마운트를 통한 쓰기를 막지만 파일 권한이 허용하는 읽기까지 막지는 않습니다. 컨테이너에 부여된 파일 접근 권한과 웹 사용자의 열람 권한을 구분해야 합니다. 화면에 표시된 보관함이나 운영팀 전용이라는 문구도 서버의 권한 검사를 대신할 수 없습니다.</p>
        </article>
      </div>
    </section>

    <section v-else-if="page === 'cause'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 / ROOT CAUSE</div>
        <h2>자료 검색 범위와 상세 조회의 권한 검사가 누락된 이유</h2>
        <p v-if="lesson">{{ lesson.content.cause }}</p>
      </article>
      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row">
          <span class="cause-number">A</span>
          <div>
            <h3>컨테이너에 과도한 파일 접근 권한 부여</h3>
            <p>현재 Docker Compose에서는 공개용 document_public과 내부 백업용 document_archive를 Flask 컨테이너의 별도 디렉터리에 읽기 전용으로 마운트합니다. 따라서 자료실 API가 실행되는 서버는 공개 안내뿐 아니라 내부 정산 CSV도 읽을 수 있습니다. 두 볼륨은 MySQL 데이터 볼륨과 별도로 관리됩니다.</p>
            <p>볼륨을 연결하는 것 자체가 정보 유출을 의미하지는 않습니다. 웹 서비스가 읽을 수 있는 자료를 외부 사용자에게 반환하는 과정에서 별도의 권한 검사가 누락될 때 정보 노출로 이어집니다.</p>
            <code>document_archive:/var/lib/vulnlab/documents/archive:ro</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">B</span>
          <div>
            <h3>입력값 검증과 사용자 열람 권한 검사의 차이</h3>
            <p>서버는 검색 요청에 포함된 보관함 이름이 처리 가능한 값인지 검사합니다. 그러나 보관함 이름이 유효하다는 사실만으로 일반 방문자가 해당 보관함을 읽을 권한이 있는 것은 아닙니다.</p>
            <p>현재 서버는 방문자의 역할과 문서의 공개 여부를 비교하지 않고 검색 대상을 선택합니다. 고정된 문서 목록 중 해당 볼륨에 실제 파일이 존재하는 문서만 검색 결과에 포함되지만, 운영팀 전용 문서의 열람 권한을 별도로 검사하지 않습니다.</p>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">C</span>
          <div>
            <h3>검색 이력에 의존하는 상세 조회 권한</h3>
            <p>서버는 검색 결과에 포함된 문서 ID를 세션에 저장합니다. 상세 조회 API는 요청한 문서 ID가 직전 검색 결과에 있었는지를 검사하지만, 해당 문서가 일반 방문자에게 공개된 자료인지는 별도로 확인하지 않습니다.</p>
            <p>검색 이력은 사용자가 어떤 결과를 받았는지 기록하는 정보이지 그 문서에 대한 열람 권한 자체가 아닙니다. 검색 단계에서 내부 문서가 목록에 포함되면 상세 조회에서도 잘못된 권한 판단이 이어집니다. 상세 API의 read_exhibit 함수는 선택한 문서의 실제 볼륨 파일을 읽어 본문을 응답에 담습니다.</p>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">D</span>
          <div>
            <h3>목록 노출과 본문 노출의 차이</h3>
            <p>검색 목록에 내부 문서의 제목과 분류가 포함되면 비공개 문서의 존재가 드러납니다. 상세 응답에 정산 내역까지 포함되면 실제 업무 정보도 노출됩니다.</p>
            <p>HTTP 200은 요청을 정상적으로 처리했다는 의미이며 사용자에게 해당 자료를 반환해도 된다는 의미는 아닙니다. 실습에서는 일반 방문자의 상세 응답에 실제 백업 볼륨에서 읽은 운영팀 전용 가상 정산 본문이 포함되는지를 성공 판정 기준으로 사용합니다.</p>
          </div>
        </div>
      </article>
    </section>

    <div v-else class="lab-grid">
      <div class="lab-main">
        <LessonScenario title="예매 서비스 문서 보관함">
          <b>Vuln Cinema</b> 운영팀은 예매 안내와 점검 공지를 공개 볼륨에, 정산 사본은 별도의 내부 백업 볼륨에 저장합니다. 개발팀은 문서 관리의 편의성을 위해 자료실 API를 운영하는 Flask 컨테이너에 두 볼륨을 읽기 전용으로 연결했습니다. 당신은 일반 방문자의 관점에서 공개 문서만 제공되는지, 검색 결과와 상세 열람 응답에 내부 자료가 포함되는지 점검해야 합니다.
        </LessonScenario>
        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>일반 방문자의 열람 정책이 목록과 본문에 각각 적용됐는지 판단하세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>방문자에게 허용된 문서를 확인합니다.</p></div><div><span>02</span><p>목록의 문서명과 공개 대상을 대조합니다.</p></div><div><span>03</span><p>상세 응답에 어떤 자료가 담겼는지 확인합니다.</p></div></div></article>

        <article class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>공개 자료실</h2></div><span class="method-pill">GET</span></div>
          <p class="exercise-description">이 실습은 로그인 없이 모든 요청을 일반 방문자의 요청으로 가정합니다. 검색 결과에 표시된 공개 대상과 상세 응답을 비교하세요. 문서가 목록에 나타난 시점과 본문까지 전달된 시점을 구분해 보세요.</p>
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
            <div v-if="result.data.storage" class="request-preview"><div class="preview-label">Docker Volume 저장 위치 (Compose 설정)</div><code>{{ result.data.storage.volume }} : {{ result.data.storage.mount_path }}</code></div>
            <template v-if="result.data.body"><div class="result-summary">{{ result.data.label }}</div><pre class="lab-code">{{ result.data.body }}</pre></template>
            <div class="lab-verdict" :class="result.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'"><b>{{ result.evaluation.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b><p>{{ result.evaluation.reason }}</p></div>
          </template>
          <div v-else class="result-summary">{{ result.error.message }}</div>
          <details class="lab-raw"><summary>응답 본문</summary><pre class="lab-code">{{ JSON.stringify(result, null, 2) }}</pre></details>
        </article>
        <LessonCodeReview v-if="solved" :review="review" />
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>접근 제어 누락</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>공개 자료실</b></div><div class="info-item"><small>저장 방식</small><b>Named Volume (:ro)</b></div></article>
        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <template v-if="progress">
            <p v-if="progress.solved">실습을 완료했습니다. 안전한 코드 비교와 코드 리뷰를 살펴보세요.</p>
            <ol v-if="progress.hints.length" class="lab-hints"><li v-for="hint in progress.hints" :key="hint">{{ hint }}</li></ol>
            <p v-if="!progress.solved && progress.next_hint_in">{{ progress.next_hint_in }}번 더 실패하면 다음 힌트가 공개됩니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <p v-else-if="!progress.solved && !progress.next_hint_in">모든 힌트가 공개되었습니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <div class="tip-divider"></div><small>실패 {{ progress.failures }}회 · 힌트는 {{ progress.failures_per_hint }}번 실패할 때마다 하나씩 공개됩니다.</small>
          </template>
          <p v-else>요청을 보내면 진행 상황에 따라 힌트가 공개됩니다.</p>
        </article>
        <div class="safety-note"><span>ⓘ</span><p>실습용 공개 문서와 가상 정산 백업만 사용합니다. 로컬 교육 환경에서만 사용하세요.</p></div>
      </aside>
    </div>
  </div>
</template>
