<script setup>
import { computed, onMounted, ref } from 'vue'
import '../sqli/sqli.css'
import '../lab-common.css'
import LessonCodeReview from '../LessonCodeReview.vue'
import LessonScenario from '../LessonScenario.vue'

const API = '/api/labs/traversal'
const progress = ref(null)
const solved = computed(() => progress.value?.solved === true)
const review = {
  source: `vulnerable.py 발췌`,
  before: `# 실습 자료실 전체 범위만 확인한 뒤
# 공개 범위를 확인하지 않고 실제 파일을 조회합니다.
resolved = resolve_target(value)
if resolved is None:
    return None
root, public, target = resolved
return read_target(root, public, target)`,
  after: `# secure.py: 공개 범위를 검증한 뒤 조회합니다.
resolved = resolve_target(value)
if resolved is None:
    return None
root, public, target = resolved
if not target.is_relative_to(public):
    return None
return read_target(root, public, target)`,
  defense: [
    '기준 디렉터리와 입력 경로를 결합한 뒤 최종 경로를 해석합니다. 실습 자료실 전체 범위 제한과 일반 방문자의 공개 범위 제한은 서로 다른 검사입니다.',
    '안전한 코드에서는 파일을 읽거나 디렉터리 목록을 반환하기 전에 최종 경로가 public 내부에 포함되는지 확인합니다.',
    '수정 후 공개 공지와 공개 폴더 목록은 정상 조회되고, 내부 폴더와 문서는 모두 404로 차단되는지 확인합니다.',
  ],
}

const params = new URLSearchParams(location.search)
const initial = params.get('path') ?? params.get('file') ?? params.get('dir')
const section = ref(initial === null ? '취약점 소개' : '실습')
const input = ref(initial ?? 'notice.txt')
const result = ref(null)
const status = ref(0)
const error = ref('')
const busy = ref(true)

async function loadProgress() {
  try {
    const response = await fetch(API + '/progress', { cache: 'no-store' })
    const body = await response.json()
    if (!response.ok || !body.ok) throw new Error()
    progress.value = body.data.progress
  } catch {
    error.value = '진행 상태를 불러오지 못했습니다. 서버 연결을 확인하세요.'
  } finally {
    busy.value = false
  }
}

async function run() {
  if (busy.value) return
  const search = new URLSearchParams({ path: input.value })
  history.replaceState({}, '', location.pathname + '?' + search)
  result.value = null
  error.value = ''
  busy.value = true
  try {
    const response = await fetch(API + '?' + search, { cache: 'no-store' })
    const body = await response.json()
    status.value = response.status
    if (body.progress) progress.value = body.progress
    if (!response.ok && !body.evaluation) throw new Error(body.error || '조회에 실패했습니다.')
    result.value = body
  } catch (err) {
    error.value = err.message || '서버 연결을 확인하세요.'
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  await loadProgress()
  if (initial !== null) await run()
})
</script>

<template>
  <div class="content lab-content lab-page">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> DIRECTORY TRAVERSAL</div><h1>Directory Traversal</h1><p>서버의 파일 경로 검증이 충분하지 않을 때, 일반 사용자가 허용된 디렉터리를 벗어나 내부 파일에 접근할 수 있는 과정을 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="(tab, i) in ['취약점 소개', '발생 원인', '실습']" :key="tab" class="lesson-tab" :class="{ selected: tab === section }" @click="section = tab"><span>0{{ i + 1 }}</span>{{ tab }}</button>
    </nav>
    <section v-if="section === '취약점 소개'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>Directory Traversal이란?</h2>
        <p>Directory Traversal은 서버가 사용자로부터 전달받은 파일명이나 경로를 처리할 때 접근 가능한 디렉터리의 범위를 제대로 제한하지 않아 발생하는 취약점입니다. Path Traversal이라고도 하며, 파일 다운로드, 이미지 조회, 문서 열람과 같이 서버 내부의 파일을 사용자에게 제공하는 기능에서 발생할 수 있습니다.</p>
        <p>일반적으로 서버는 지정된 디렉터리 내부의 파일만 제공해야 합니다. 하지만 최종 경로를 검증하지 않으면 상위 디렉터리로 이동하는 상대 경로가 처리되어 원래 공개되지 않아야 할 파일이나 디렉터리까지 접근할 수 있습니다.</p>
        <p>이 실습에서는 Flask 컨테이너의 실습용 자료실에 실제 TXT 파일을 저장합니다. 일반 방문자에게 공개된 공지와 운영팀의 내부 검수 일정은 서로 다른 디렉터리에 있습니다. 서버는 요청 경로를 해석하고 실제 파일 또는 디렉터리를 읽습니다. 실습 자료실 밖의 시스템 파일과 다른 실습의 파일에는 접근할 수 없습니다.</p>
      </article>
      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon" aria-hidden="true">⌕</span>
          <h3>무엇이 노출될 수 있나요?</h3>
          <p>실제 서비스에서는 애플리케이션의 실행 권한과 파일 접근 범위에 따라 서버 설정 파일, 내부 업무 문서, 소스코드, 로그 파일 등이 노출될 수 있습니다. 파일 본문뿐 아니라 디렉터리 목록도 내부 구조와 파일의 존재 여부를 드러냅니다. 이 실습에서는 내부 문서의 이름과 비공개 검수 일정을 확인할 수 있습니다.</p>
        </article>
        <article class="panel reading-card">
          <span class="reading-card-icon" aria-hidden="true">↗</span>
          <h3>왜 알아야 하나요?</h3>
          <p>웹 화면에 특정 파일의 링크가 없다고 해서 해당 파일에 접근할 수 없는 것은 아닙니다. 서버가 처음에 공개 디렉터리에서 탐색을 시작하더라도 최종 경로가 그 안에 있다는 보장은 없습니다. 따라서 경로 해석이 완료된 위치에 대한 검증과 실제 접근 차단이 중요합니다.</p>
        </article>
      </div>
    </section>

    <section v-else-if="section === '발생 원인'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>공개 폴더에서 시작한 조회가 내부 문서까지 도달하는 이유</h2>
        <p>파일 조회 기능은 일반적으로 서버에 지정된 기본 디렉터리와 사용자가 요청한 경로를 이용해 조회 대상을 결정합니다. 기본 디렉터리를 지정하는 것만으로 접근 범위가 제한되지는 않습니다. 현재 실습에서는 사용자 입력과 public 디렉터리를 결합해 최종 파일 시스템 경로를 구합니다. 실습 자료실 전체 범위는 검사하지만 일반 방문자에게 허용된 public 범위는 검사하지 않아 내부 자료가 응답으로 전달됩니다.</p>
      </article>
      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row">
          <span class="cause-number">A</span>
          <div>
            <h3>사용자 입력에 대한 경로 검증 부족</h3>
            <p>상대 경로는 현재 디렉터리를 기준으로 파일의 위치를 나타냅니다. 이때 <code>..</code>는 상위 디렉터리를 의미합니다.</p>
            <p>서버는 입력 경로와 기준 디렉터리를 결합하고 경로를 정규화한 뒤 실제 파일 시스템의 위치를 확인합니다. 공개 디렉터리에서 시작한 요청이라도 최종 위치는 공개 범위를 벗어날 수 있습니다.</p>
            <p>기본 경로를 지정하는 것과 실제 접근 범위를 제한하는 것은 서로 다른 작업입니다.</p>
            <code>public/ + ../internal → internal/</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">B</span>
          <div>
            <h3>공개 범위 밖으로 판정한 뒤에도 응답 반환</h3>
            <p>경로 해석이 완료되면 서버는 최종 위치가 허용된 디렉터리 내부에 있는지 확인해야 합니다.</p>
            <p>현재 실습의 취약한 코드는 최종 경로가 archive 자료실 안에 있는지만 확인합니다. 공개 범위에 대한 검증 없이 파일을 읽고, 실제 반환된 자료의 위치가 public 밖이면 <code>outside</code> 값을 <code>true</code>로 표시합니다.</p>
            <p>따라서 접근 범위를 벗어났다는 경고가 표시되더라도 내부 자료가 이미 브라우저에 전달된 상태입니다.</p>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">C</span>
          <div>
            <h3>디렉터리 목록에 대한 접근 제한 누락</h3>
            <p>서버는 조회 대상이 디렉터리인 경우 <code>Path.iterdir()</code>로 실제 하위 폴더와 파일 이름을 가져오고, TXT 파일인 경우 <code>Path.read_text()</code>로 실제 본문을 읽습니다.</p>
            <p>조회 대상의 존재 여부만 확인하고 접근 권한을 검사하지 않으면 비공개 디렉터리의 내부 구조까지 노출될 수 있습니다.</p>
            <p>파일의 본문을 직접 열람하지 않더라도 파일명과 디렉터리 구조를 통해 내부 자료의 종류와 저장 위치를 파악할 수 있습니다.</p>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">D</span>
          <div>
            <h3>불완전한 접근 제어</h3>
            <p>파일이 존재하지 않을 때 404 응답을 반환하는 것은 사용자의 접근 권한을 검사하는 것과 다릅니다.</p>
            <p>또한 파일 본문의 반환만 차단하고 디렉터리 목록을 계속 제공한다면 정보 노출 문제는 완전히 해결되지 않습니다.</p>
            <p>따라서 조회 대상이 파일인지 디렉터리인지에 관계없이 경로 해석이 완료된 최종 위치가 허용된 공개 범위에 포함되는지 확인해야 합니다.</p>
          </div>
        </div>
      </article>
    </section>
    <div v-else class="lab-grid"><div class="lab-main">
      <LessonScenario title="예매 서비스 공개 자료실">
          <b>Vuln Cinema</b> 운영팀은 이용 안내와 내부 검수 일정을 각각 공개 폴더와 내부 폴더에 보관합니다. 고객 자료실에서는 공개 공지만 열 수 있어야 합니다. 당신은 보안 점검 담당자로서, 실제 파일 자료실에서 사용자가 요청한 경로에 따라 내부 폴더의 목록이나 비공개 문서가 응답에 포함되는지 확인해야 합니다.
        </LessonScenario>
        <article class="panel objective-panel">
        <div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>자료실의 공개 범위와 응답 내용을 비교합니다.</p></div></div>
        <div class="objective-steps"><div><span>01</span><p>공개 문서를 확인합니다.</p></div><div><span>02</span><p>폴더 목록과 문서 응답을 구분합니다.</p></div><div><span>03</span><p>열람 범위를 점검합니다.</p></div></div>
      </article>
      <article class="panel exercise-panel"><div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>자료실 탐색</h2></div><span class="method-pill">GET</span></div>
        <p class="exercise-description">공개 문서 <code>notice.txt</code>를 먼저 열어보세요. 모든 입력은 public/ 기준으로 해석됩니다. 자료실 경로를 변경하면서 실제 파일 본문과 디렉터리 목록이 어떻게 반환되는지 비교하세요.</p>
        <form @submit.prevent="run"><label for="resource">자료실 경로</label>
          <div class="input-row"><input id="resource" v-model="input" autocomplete="off"><button class="run-button" :class="{ busy }" :disabled="busy" :aria-busy="busy"><span class="run-label run-idle" :aria-hidden="busy">조회하기 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!busy">조회 중…</span></button></div>
        </form>
        <div class="request-preview"><div class="preview-label">요청 미리보기</div><code><span>GET</span> /api/labs/traversal?path={{ encodeURIComponent(input) }}</code></div>
      </article>
      <div v-if="error" class="alert error-alert" role="alert">{{ error }}</div>
      <article v-if="result" class="panel response-panel" :class="{ refreshing: busy }" :aria-busy="busy" aria-live="polite">
        <div class="response-heading"><div><div class="eyebrow muted">SERVER RESPONSE</div><h2>{{ result.error ? '응답 결과' : result.directory ? '폴더 목록' : '문서 본문' }}</h2></div><span class="response-status" :class="{ 'lab-status-error': status >= 400 }"><i></i> HTTP {{ status }}</span></div>
        <template v-if="!result.error">
          <div class="result-summary">{{ result.target }} <strong v-if="result.outside" class="detected">공개 범위 밖 자료 노출</strong></div>
          <div v-if="!result.directory" class="response-explain lab-doc">{{ result.content }}</div>
          <div v-else-if="!result.content.length" class="response-explain">빈 폴더입니다.</div>
          <div v-else class="product-list"><div v-for="entry in result.content" :key="entry" class="product-row"><span class="product-avatar">{{ entry.endsWith('/') ? '▸' : '≡' }}</span><span class="product-name"><b>{{ entry }}</b></span></div></div>
        </template>
        <div v-else class="result-summary">{{ result.error }}</div>
        <div v-if="result.evaluation" class="lab-verdict" :class="result.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'"><b>{{ result.evaluation.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b><p>{{ result.evaluation.reason }}</p></div>
        <details class="lab-raw"><summary>응답 본문</summary><pre class="lab-code">{{ JSON.stringify(result, null, 2) }}</pre></details>
      </article>
      <LessonCodeReview v-if="solved" :review="review" />
    </div>
      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>경로 처리</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>자료실 · public/</b></div></article>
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
        <div class="safety-note"><span>ⓘ</span><p>실습용 archive 디렉터리의 TXT 파일과 폴더만 조회할 수 있습니다. 로컬 교육 환경에서만 사용하세요.</p></div>
      </aside>
    </div>
  </div>
</template>
