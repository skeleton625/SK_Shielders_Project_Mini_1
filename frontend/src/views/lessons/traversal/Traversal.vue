<script setup>
import { ref } from 'vue'
import '../sqli/sqli.css'
import '../lab-common.css'
import LessonCodeReview from '../LessonCodeReview.vue'
import LessonScenario from '../LessonScenario.vue'

const solved = ref(false)
const review = {
  source: `routes.py 발췌`,
  before: `# lookup은 공개 범위 밖인 경우에도 결과를 만든다.
result = lookup(request.args.get("path", "notice.txt"))
if result is None:
    return jsonify(error="가상 자료실에서 해당 경로를 열 수 없습니다."), 404
return jsonify(result)`,
  after: `result = lookup(request.args.get("path", "notice.txt"))
if result is None or result["outside"]:
    return jsonify(error="자료를 찾을 수 없습니다."), 404
return jsonify(result)`,
  defense: [
    '가상 자료실에서 lookup은 입력 경로를 해석한 뒤 최종 위치가 public 밖인지 outside에 기록합니다.',
    '서버는 이 값을 응답 전에 확인합니다. 범위 밖이면 폴더 목록과 파일 본문 모두 같은 404 응답으로 처리합니다.',
    '수정 후 공개 공지와 공개 폴더 목록은 계속 열리고, 비공개 폴더와 그 안의 문서는 모두 차단되는지 확인합니다.',
  ],
}

const params = new URLSearchParams(location.search)
const initial = params.get('path') ?? params.get('file') ?? params.get('dir')
const section = ref(initial === null ? '취약점 소개' : '실습')
const input = ref(initial ?? 'notice.txt')
const result = ref(null)
const error = ref('')
const busy = ref(false)

async function run() {
  const search = new URLSearchParams({ path: input.value })
  history.replaceState({}, '', location.pathname + '?' + search)
  result.value = null
  error.value = ''
  busy.value = true
  try {
    const response = await fetch('/api/labs/traversal?' + search)
    const body = await response.json()
    if (!response.ok) throw new Error(body.error || '조회에 실패했습니다.')
    result.value = body
    if (body.outside === true) solved.value = true
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}
if (initial !== null) run()
</script>

<template>
  <div class="content lab-content">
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
        <p>이 실습에서는 실제 운영체제의 파일 시스템 대신 가상 자료실을 사용합니다. 일반 방문자에게 공개된 공지와 내부 검수 일정이 서로 다른 폴더에 보관되어 있으며, 서버가 경로를 처리하는 방식에 따라 파일 본문이나 폴더 목록이 노출될 수 있습니다.</p>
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
        <p>파일 조회 기능은 일반적으로 서버에 지정된 기본 디렉터리와 사용자가 요청한 경로를 이용해 조회 대상을 결정합니다. 기본 디렉터리를 지정하는 것만으로 접근 범위가 제한되지는 않습니다. 현재 실습에서는 최종 위치가 공개 폴더 밖인지 판단하지만, 그 결과를 접근 거부에 사용하지 않아 내부 자료가 응답으로 전달됩니다.</p>
      </article>
      <article class="panel cause-panel">
        <div class="cause-row">
          <span class="cause-number">A</span>
          <div>
            <h3>사용자 입력에 대한 경로 검증 부족</h3>
            <p>상대 경로는 현재 디렉터리를 기준으로 파일의 위치를 나타냅니다. 이때 <code>..</code>는 상위 디렉터리를 의미합니다.</p>
            <p>서버가 사용자가 입력한 상대 경로를 그대로 해석하면, 공개 디렉터리에서 시작한 요청이라도 최종적으로 공개 범위를 벗어난 위치에 도달할 수 있습니다.</p>
            <p>기본 경로를 지정하는 것과 실제 접근 범위를 제한하는 것은 서로 다른 작업입니다.</p>
            <code>public/ + ../internal → internal/</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">B</span>
          <div>
            <h3>공개 범위 밖으로 판정한 뒤에도 응답 반환</h3>
            <p>경로 해석이 완료되면 서버는 최종 위치가 허용된 디렉터리 내부에 있는지 확인해야 합니다.</p>
            <p>현재 실습에서는 공개 범위를 벗어난 경로에 대해 <code>outside</code> 값을 <code>true</code>로 설정하지만, 조회 자체는 차단하지 않습니다.</p>
            <p>따라서 접근 범위를 벗어났다는 경고가 표시되더라도 내부 자료가 이미 브라우저에 전달된 상태입니다.</p>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">C</span>
          <div>
            <h3>디렉터리 목록에 대한 접근 제한 누락</h3>
            <p>서버의 lookup 함수는 조회 대상이 디렉터리인 경우 하위 폴더와 파일의 이름을 반환하고, 파일인 경우 해당 문서의 본문을 반환합니다.</p>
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
          <b>Vuln Cinema</b> 운영팀은 이용 안내와 내부 검수 일정을 각각 공개 폴더와 내부 폴더에 보관합니다. 고객 자료실에서는 공개 공지만 열 수 있어야 합니다. 당신은 보안 점검 담당자로서, 가상 자료실에서 사용자가 요청한 경로에 따라 내부 폴더의 목록이나 비공개 문서가 응답에 포함되는지 확인해야 합니다.
        </LessonScenario>
        <article class="panel objective-panel">
        <div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>자료실의 공개 범위와 응답 내용을 비교합니다.</p></div></div>
        <div class="objective-steps"><div><span>01</span><p>공개 문서를 확인합니다.</p></div><div><span>02</span><p>폴더 목록과 문서 응답을 구분합니다.</p></div><div><span>03</span><p>열람 범위를 점검합니다.</p></div></div>
      </article>
      <article class="panel exercise-panel"><div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>자료실 탐색</h2></div><span class="method-pill">GET</span></div>
        <p class="exercise-description">공개 문서 <code>notice.txt</code>를 먼저 열어보세요. 모든 입력은 public/ 기준입니다. <code>../</code>로 상위 목록을 확인하고, 표시된 이름을 이용해 폴더나 문서를 열어보세요.</p>
        <form @submit.prevent="run"><label for="resource">자료실 경로</label>
          <div class="input-row"><input id="resource" v-model="input" autocomplete="off"><button class="run-button" :class="{ busy }" :disabled="busy" :aria-busy="busy"><span class="run-label run-idle" :aria-hidden="busy">조회하기 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!busy">조회 중…</span></button></div>
        </form>
        <div class="request-preview"><div class="preview-label">요청 미리보기</div><code><span>GET</span> /api/labs/traversal?path={{ encodeURIComponent(input) }}</code></div>
      </article>
      <div v-if="error" class="alert error-alert" role="alert">{{ error }}</div>
      <article v-if="result" class="panel response-panel" aria-live="polite"><div class="response-heading"><div><div class="eyebrow muted">SERVER RESPONSE</div><h2>{{ result.directory ? '폴더 목록' : '문서 본문' }}</h2></div><span class="response-status"><i></i> 200 OK</span></div>
        <div class="result-summary">{{ result.target }} <strong v-if="result.outside" class="detected">공개 범위 밖 자료 노출</strong></div>
        <div v-if="!result.directory" class="response-explain lab-doc">{{ result.content }}</div>
        <div v-else-if="!result.content.length" class="response-explain">빈 폴더입니다.</div>
        <div v-else class="product-list"><div v-for="entry in result.content" :key="entry" class="product-row"><span class="product-avatar">{{ entry.endsWith('/') ? '▸' : '≡' }}</span><span class="product-name"><b>{{ entry }}</b></span></div></div>
      </article>
      <LessonCodeReview v-if="solved" :review="review" />
    </div>
      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>경로 처리</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>자료실 · public/</b></div></article>
        <article class="panel tip-panel"><div class="tip-heading"><span>✦</span> 학습 힌트</div><p>모든 입력은 public/에서 출발합니다. 응답에 표시된 대상 경로가 공개 범위 안에 있는지 확인하세요.</p><div class="tip-divider"></div><small>가상 자료실의 예시 응답을 사용합니다.</small></article>
        <div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육 환경에서만 사용하세요.</p></div>
      </aside>
    </div>
  </div>
</template>
