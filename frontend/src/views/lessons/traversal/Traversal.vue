<script setup>
import { ref } from 'vue'
import '../sqli/sqli.css'
import '../lab-common.css'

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
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> DIRECTORY TRAVERSAL</div><h1>Directory Traversal</h1><p>하나의 자료실에서 경로에 따라 달라지는 폴더 목록과 문서 본문을 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="(tab, i) in ['취약점 소개', '발생 원인', '실습']" :key="tab" class="lesson-tab" :class="{ selected: tab === section }" @click="section = tab"><span>0{{ i + 1 }}</span>{{ tab }}</button>
    </nav>
    <section v-if="section === '취약점 소개'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>Directory Traversal이란?</h2>
        <p>경로 탐색은 서버가 사용자 입력으로 결정된 최종 경로를 허용된 디렉터리 안으로 제한하지 않아, 공개 범위 밖의 파일이나 폴더까지 조회할 수 있게 되는 취약점입니다.</p>
        <p>이 자료실에서 일반 방문자에게 공개된 문서는 <code>public/notice.txt</code>입니다. 같은 입력창에서 경로를 바꾸면 응답에 어떤 폴더 이름과 문서 내용이 나타나는지 확인해 보세요.</p>
      </article>
      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon" aria-hidden="true">⌕</span>
          <h3>무엇이 노출될 수 있나요?</h3>
          <p>폴더 목록에는 내부 자료의 이름과 보관 위치가 드러납니다. 이 자료실에서는 목록을 통해 <code>schedule.txt</code>라는 파일의 존재를 알 수 있고, 문서 본문에서는 비공개 검수 일정을 확인할 수 있습니다.</p>
        </article>
        <article class="panel reading-card">
          <span class="reading-card-icon" aria-hidden="true">↗</span>
          <h3>왜 알아야 하나요?</h3>
          <p>공개 화면에 내부 문서의 링크가 없어도 서버는 방문자가 직접 입력한 경로를 받습니다. 파일과 폴더 목록 모두에 열람 권한을 적용해야 내부 자료의 내용과 이름을 함께 보호할 수 있습니다.</p>
        </article>
      </div>
    </section>

    <section v-else-if="section === '발생 원인'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>공개 폴더에서 시작한 조회가 내부 문서까지 도달하는 이유</h2>
        <p>서버는 방문자가 입력한 경로를 <code>public/</code>에서 출발해 해석합니다. 접근 허용 여부는 경로 해석이 끝난 뒤 도착한 대상을 기준으로 판단해야 합니다.</p>
      </article>
      <article class="panel cause-panel">
        <div class="cause-row">
          <span class="cause-number">A</span>
          <div>
            <h3>경로의 시작 위치만 지정</h3>
            <p>경로에 포함된 <code>..</code>를 처리하면 현재 위치가 한 단계 위로 이동합니다. 따라서 공개 자료실에서 조회를 시작해도 최종 대상이 같은 상위 폴더에 있는 <code>internal/</code>이 될 수 있습니다.</p>
            <code>public/ + ../internal → internal/</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">B</span>
          <div>
            <h3>공개 범위 밖으로 판정한 뒤에도 응답 반환</h3>
            <p>서버는 최종 대상이 공개 범위 밖이면 <code>outside</code> 값을 <code>true</code>로 설정합니다. 화면에는 경고가 표시되지만, 서버가 요청을 거부하지 않아 내부 폴더 목록과 문서 본문이 브라우저에 전달됩니다.</p>
          </div>
        </div>
      </article>
    </section>
    <div v-else class="lab-grid"><div class="lab-main">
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
      </article></div>
      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>경로 처리</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>자료실 · public/</b></div></article>
        <article class="panel tip-panel"><div class="tip-heading"><span>✦</span> 학습 힌트</div><p>모든 입력은 public/에서 출발합니다. 응답에 표시된 대상 경로가 공개 범위 안에 있는지 확인하세요.</p><div class="tip-divider"></div><small>가상 자료실의 예시 응답을 사용합니다.</small></article>
        <div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육 환경에서만 사용하세요.</p></div>
      </aside>
    </div>
  </div>
</template>
