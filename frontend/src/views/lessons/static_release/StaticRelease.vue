<script setup>
import { computed, ref } from 'vue'
import '../sqli/sqli.css'
import '../lab-common.css'
import LessonCodeReview from '../LessonCodeReview.vue'
import LessonScenario from '../LessonScenario.vue'

const STORAGE_KEY = 'vulnlab.static_release.progress.v1'
const FAILURES_PER_HINT = 2
const HINTS = [
  '공개 릴리스 노트의 본문에는 같은 버전에 보관된 문서의 종류를 확인할 수 있는 단서가 있습니다.',
  '문서 대장에 표시된 공개본과 내부 검수본의 이름을 현재 주소의 파일명과 비교하세요.',
  '내부 검수본이 실제로 열리면 문서 마지막 줄에 표시된 검수 번호를 확인하세요.',
]
function restoreProgress() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || '{}')
    return { failures: Number.isSafeInteger(saved.failures) && saved.failures >= 0 ? saved.failures : 0, solved: saved.solved === true }
  } catch { return { failures: 0, solved: false } }
}
const saved = restoreProgress()
const failures = ref(saved.failures)
const solved = ref(saved.solved)
const busy = ref(false)
const progress = computed(() => {
  const revealed = Math.min(HINTS.length, Math.floor(failures.value / FAILURES_PER_HINT))
  return {
    failures: failures.value,
    solved: solved.value,
    hints: HINTS.slice(0, revealed),
    total_hints: HINTS.length,
    failures_per_hint: FAILURES_PER_HINT,
    next_hint_in: !solved.value && revealed < HINTS.length ? FAILURES_PER_HINT - failures.value % FAILURES_PER_HINT : null,
  }
})
function saveProgress() {
  try { sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ failures: failures.value, solved: solved.value })) } catch { /* Storage may be unavailable. */ }
}
const review = {
  source: `release_lab/Dockerfile 및 default.conf 발췌`,
  before: `COPY public.txt /srv/release-records/1.4/public.txt
COPY before/review.txt /srv/release-records/1.4/review.txt

# default.conf
location = /release-records/1.4/public.txt { try_files $uri =404; }
location = /release-records/1.4/review.txt { try_files $uri =404; }
location / { return 404; }`,
  after: `# 공개 승인된 문서만 이미지에 포함한다.
COPY public.txt /srv/release-records/1.4/public.txt

# default.conf: 공개 파일만 제공
location = /release-records/1.4/public.txt { try_files $uri =404; }
location / { return 404; }`,
  defense: [
    '현재 Dockerfile은 공개 노트와 검수본을 함께 복사하고, Nginx 설정도 두 파일을 제공합니다.',
    '이미지를 만들 때 공개 승인 목록에 있는 문서만 복사합니다. Nginx 설정에서도 검수본 전용 location을 제거하고 나머지 요청은 404로 처리합니다.',
    '새 이미지로 배포한 뒤 공개 노트는 200으로 열리고, 검수본은 404를 반환하는지 각각 확인합니다.',
  ],
}

const tabs = ['취약점 소개', '발생 원인', '실습']
const selected = ref(tabs[0])
const evidence = ref('')
const verdict = ref(null)

async function verify() {
  if (busy.value) return
  const entered = evidence.value.trim().toUpperCase()
  if (entered !== 'QA-1407') {
    if (!solved.value) failures.value += 1
    saveProgress()
    verdict.value = { success: false, text: '검수본 마지막 줄에 적힌 번호를 확인하세요.' }
    return
  }
  busy.value = true
  verdict.value = null
  try {
    // The recorded code is not sufficient: confirm that Nginx actually serves the fixture.
    const response = await fetch('/release-records/1.4/review.txt', { cache: 'no-store' })
    const text = await response.text()
    const success = response.status === 200
      && (response.headers.get('content-type') || '').includes('text/plain')
      && text.split(/\r?\n/).some(line => line.trim() === `검수 번호: ${entered}`)
    if (success) {
      solved.value = true
      saveProgress()
    }
    verdict.value = {
      success,
      text: success ? '검수 번호가 일치하고 Nginx가 실제 검수본을 반환했습니다.' : '현재 웹 서버에서 검수본이 반환되는지 확인하세요.',
    }
  } catch {
    verdict.value = { success: false, text: '웹 서버 응답을 확인하지 못했습니다. 연결 상태를 확인하세요.' }
  } finally { busy.value = false }
}
</script>

<template>
  <div class="content lab-content lab-page">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> STATIC FILE DEPLOYMENT</div><h1>정적 파일 오배포</h1><p>Docker 이미지 빌드 및 웹 서버 설정 과정에서 비공개 파일이 외부에 제공되는 원리와 배포 환경에서 발생할 수 있는 정보 노출을 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="학습 섹션">
      <button v-for="(tab, i) in tabs" :key="tab" class="lesson-tab" :class="{selected: selected === tab}" :aria-pressed="selected === tab" @click="selected = tab"><span>0{{ i + 1 }}</span>{{ tab }}</button>
    </nav>
    <section v-if="selected === tabs[0]" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>정적 파일 오배포란?</h2>
        <p>정적 파일은 요청을 받을 때마다 별도의 데이터 처리나 페이지 생성 과정을 거치지 않고 웹 서버가 저장된 형태로 제공할 수 있는 파일입니다. HTML, CSS, JavaScript, 이미지, 텍스트 문서 등이 대표적인 예시입니다. 웹 서버는 설정에 따라 사용자가 요청한 URL에 대응하는 파일을 찾아 반환합니다.</p>
        <p>정적 파일 오배포는 개발이나 배포 과정에서 내부적으로만 사용해야 하는 문서, 설정 파일, 백업 파일 등이 웹 서버의 공개 범위에 포함되어 외부 사용자가 접근할 수 있게 되는 문제입니다. 웹 화면에 파일의 링크가 없어도 웹 서버가 해당 파일의 요청을 허용하면 내용이 노출될 수 있습니다.</p>
        <p>이 실습의 버전 1.4에서 공개 승인된 자료는 예매 내역 정렬 기능을 소개하는 릴리스 노트 한 건입니다. 그러나 내부 검수 메모도 이미지에 포함되어 있으며 Nginx가 두 문서를 제공하도록 설정되어 있습니다.</p>
      </article>
      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon" aria-hidden="true">⌕</span>
          <h3>무엇이 노출될 수 있나요?</h3>
          <p>개발 중 생성한 백업 파일, 내부 검수 문서, 미공개 기능 및 출시 일정, 소스코드, 설정 파일 등이 노출될 수 있습니다. 설정 파일에 인증 정보가 포함되어 있다면 다른 시스템의 보안에도 영향을 줄 수 있습니다. 이 실습에서는 내부 검수 메모에 기록된 다음 배포의 시범 적용 기능과 검수 번호가 노출됩니다.</p>
        </article>
        <article class="panel reading-card">
          <span class="reading-card-icon" aria-hidden="true">↗</span>
          <h3>왜 알아야 하나요?</h3>
          <p>정적 파일의 접근 가능 여부는 웹 화면의 메뉴가 아니라 실제 배포된 파일과 웹 서버의 설정에 의해 결정됩니다. 애플리케이션의 인증 및 권한 검사가 정상이어도 별도로 제공되는 정적 파일에는 그 검사가 적용되지 않을 수 있습니다. 따라서 애플리케이션 코드뿐 아니라 Docker 이미지 빌드와 웹 서버의 공개 범위도 확인해야 합니다.</p>
        </article>
      </div>
    </section>
    <section v-else-if="selected === tabs[1]" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>Docker 이미지 빌드와 웹 서버의 공개 범위 설정 오류</h2>
        <p>빌드 컨텍스트는 Docker 빌드에서 사용할 수 있는 파일의 범위입니다. 빌드 컨텍스트에 파일이 있다는 것만으로 외부에 공개되는 것은 아닙니다. 하지만 Dockerfile이 내부 자료를 이미지에 복사하고 Nginx가 그 위치의 파일을 외부 요청에 제공하면 비공개 자료가 노출됩니다. 이미지에 포함되는 단계와 HTTP로 제공되는 단계는 서로 구분해야 합니다.</p>
      </article>
      <article class="panel cause-panel">
        <div class="lesson-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row">
          <span class="cause-number">A</span>
          <div>
            <h3>이미지 빌드 과정에서 비공개 파일 포함</h3>
            <p>Dockerfile의 <code>COPY</code> 명령은 지정된 파일이나 디렉터리를 이미지 내부로 복사합니다. 개발자가 공개 대상과 내부 자료를 제대로 구분하지 않으면 배포할 필요가 없는 파일까지 이미지에 포함될 수 있습니다.</p>
            <p>현재 <code>release_lab/Dockerfile</code>은 공개 릴리스 노트와 내부 검수본을 모두 같은 버전 디렉터리에 복사합니다. Nginx의 웹 루트가 <code>/srv</code>이므로 검수본도 웹 서버가 제공할 수 있는 위치에 놓입니다.</p>
            <code>COPY before/review.txt /srv/release-records/1.4/review.txt</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">B</span>
          <div>
            <h3>웹 서버의 비공개 파일 접근 허용</h3>
            <p>Nginx의 <code>root</code>는 요청 URI를 실제 파일 경로에 연결할 때 사용하는 기준 디렉터리를 지정합니다. <code>location</code>은 요청 URI에 적용할 처리 규칙을 선택합니다.</p>
            <p>현재 <code>release_lab/default.conf</code>에는 공개 문서뿐 아니라 내부 검수본에 대해서도 정확히 일치하는 location 규칙이 있습니다. 해당 규칙이 적용되면 파일이 존재하는 한 웹 서버가 별도의 문서 열람 권한 검사 없이 본문을 전달합니다.</p>
            <p>나머지 주소에 404를 반환하는 기본 규칙이 있어도 별도로 허용한 검수본의 요청까지 막는 것은 아닙니다. 공개 노트가 HTTP 200으로 정상 조회된다는 사실만으로 비공개 자료가 보호된다고 판단할 수 없습니다.</p>
            <code>location = /release-records/1.4/review.txt</code>
          </div>
        </div>
      </article>
    </section>
    <div v-else class="lab-grid">
      <div class="lab-main">
        <LessonScenario title="예매 서비스 버전 1.4 배포">
          <b>Vuln Cinema</b> 운영팀은 버전 1.4의 공개 릴리스 노트와 내부 검수 메모를 함께 관리합니다. 사용자에게 승인된 자료는 공개 릴리스 노트 한 건입니다. 배포 담당자는 Docker 이미지와 Nginx 설정으로 문서를 제공합니다. 당신은 배포 전 보안 점검 담당자로서 웹 서버가 공개 승인 범위를 지키는지, 내부 검수 메모가 일반 방문자의 응답에 포함되는지 확인해야 합니다.
        </LessonScenario>
        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>공개 범위와 실제 응답을 비교하세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>공개 릴리스 노트를 읽습니다.</p></div><div><span>02</span><p>문서 대장과 공개 범위를 비교합니다.</p></div><div><span>03</span><p>관찰한 검수 번호를 기록합니다.</p></div></div></article><article class="panel exercise-panel"><div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>서비스 배포 안내</h2></div><span class="method-pill">GET</span></div><p class="exercise-description">현재 버전 1.4 · 공개 승인을 받은 문서는 릴리스 노트 한 건입니다. 문서 대장을 읽고 일반 방문자가 볼 수 있는 범위를 확인하세요.</p>
          <div class="request-preview"><div class="preview-label">공개 문서 주소</div><code><span>GET</span> /release-records/1.4/public.txt</code></div>
          <div class="lab-actions"><a class="run-button lab-link-button" href="/release-records/1.4/public.txt" target="_blank" rel="noopener"><span class="run-label">릴리스 노트 보기 (새 탭) <span class="run-arrow">↗</span></span></a></div>
        </article>
        <article class="panel exercise-panel"><div class="exercise-title"><div><div class="eyebrow muted">RECORD</div><h2>관찰 결과</h2></div></div><p class="exercise-description">새 탭의 주소창에서 파일명을 직접 수정하세요. 찾은 문서의 검수 번호를 아래에 기록하세요.</p>
          <form @submit.prevent="verify"><label for="evidence">검수 번호</label><div class="input-row"><input id="evidence" v-model="evidence" required autocomplete="off" @input="verdict = null"><button class="run-button" :class="{ busy }" :disabled="busy" :aria-busy="busy"><span class="run-label run-idle" :aria-hidden="busy">확인 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!busy">확인 중…</span></button></div></form>
          <div v-if="verdict" class="lab-verdict" :class="verdict.success ? 'lab-verdict-success' : 'lab-verdict-fail'" role="status"><b>{{ verdict.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b><p>{{ verdict.text }}</p></div>
        </article>
        <LessonCodeReview v-if="solved" :review="review" />
      </div>
      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>Docker 배포</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>버전 1.4 문서 자료실</b></div></article>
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
        <div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육 환경에서만 사용하세요.</p></div>
      </aside>
    </div>
  </div>
</template>
