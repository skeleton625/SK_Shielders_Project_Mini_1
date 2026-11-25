<script setup>
import { ref } from 'vue'
import '../sqli/sqli.css'
import '../lab-common.css'

const tabs = ['취약점 소개', '발생 원인', '실습']
const selected = ref(tabs[0])
const evidence = ref('')
const verdict = ref(null)

function verify() {
  const success = evidence.value.trim().toUpperCase() === 'QA-1407'
  verdict.value = {
    success,
    text: success
      ? '검수 번호가 일치합니다. 미공개 배포 일정이 방문자에게 전달됐습니다.'
      : '검수본 마지막 줄에 적힌 번호를 확인하세요.',
  }
}
</script>

<template>
  <div class="content lab-content">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> STATIC FILE DEPLOYMENT</div><h1>정적 파일 오배포</h1><p>버전 1.4의 공개 릴리스 노트와 내부 검수본을 통해 배포된 문서의 공개 범위를 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="학습 섹션">
      <button v-for="(tab, i) in tabs" :key="tab" class="lesson-tab" :class="{selected: selected === tab}" :aria-pressed="selected === tab" @click="selected = tab"><span>0{{ i + 1 }}</span>{{ tab }}</button>
    </nav>
    <section v-if="selected === tabs[0]" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">01 · OVERVIEW</div><h2>정적 파일 오배포란?</h2><p>배포 과정에서 내부 자료가 공개 디렉터리에 섞이면, 메뉴에 링크가 없어도 웹 서버가 그 문서를 제공할 수 있습니다.</p><p>버전 1.4에서 공개 승인된 자료는 예매 내역 정렬 기능을 소개하는 릴리스 노트 한 건입니다. 배포 묶음에는 운영팀이 작성한 검수 메모도 들어 있어, 방문자가 두 문서의 본문을 모두 받을 수 있습니다.</p></article>
      <div class="reading-cards">
        <article class="panel reading-card"><span class="reading-card-icon" aria-hidden="true">⌕</span><h3>무엇이 노출될 수 있나요?</h3><p>공개 노트에는 출시된 기능이 적혀 있습니다. 검수 메모에는 다음 배포에서 시범 적용할 기능과 내부 검수 번호가 적혀 있습니다.</p></article>
        <article class="panel reading-card"><span class="reading-card-icon" aria-hidden="true">↗</span><h3>왜 알아야 하나요?</h3><p>웹 화면의 링크 목록과 서버가 제공하는 파일 목록은 다를 수 있습니다. 릴리스 검수에서는 승인한 문서 목록과 실제 이미지에 복사된 파일을 비교해야 합니다.</p></article>
      </div>
</section>
    <section v-else-if="selected === tabs[1]" class="reading-section">
      <article class="panel reading-hero"><div class="reading-kicker">02 · ROOT CAUSE</div><h2>어느 단계에서 문서가 공개될까요?</h2><p>빌드 컨텍스트는 Docker가 복사할 수 있는 파일의 범위입니다. 파일이 이미지에 복사되고 웹 서버가 그 위치를 제공하면 주소를 통해 열립니다.</p></article>
      <article class="panel cause-panel"><div class="cause-row"><span class="cause-number">A</span><div><h3>Docker 이미지에 포함된 문서</h3><p>이 프로젝트의 release_lab/Dockerfile은 공개 노트와 교육용 검수본을 같은 버전 디렉터리로 복사합니다.</p></div></div>
<div class="cause-row"><span class="cause-number">B</span><div><h3>Nginx가 제공하는 위치</h3><p>release_lab/default.conf는 두 문서의 요청을 해당 파일에 연결합니다. 두 조건이 겹치면서 검수 메모도 HTTP 응답으로 전달됩니다.</p></div></div></article>
</section>
    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>공개 범위와 실제 응답을 비교하세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>공개 릴리스 노트를 읽습니다.</p></div><div><span>02</span><p>문서 대장과 공개 범위를 비교합니다.</p></div><div><span>03</span><p>관찰한 검수 번호를 기록합니다.</p></div></div></article><article class="panel exercise-panel"><div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>서비스 배포 안내</h2></div><span class="method-pill">GET</span></div><p class="exercise-description">현재 버전 1.4 · 공개 승인을 받은 문서는 릴리스 노트 한 건입니다. 문서 대장을 읽고 일반 방문자가 볼 수 있는 범위를 확인하세요.</p>
          <div class="request-preview"><div class="preview-label">공개 문서 주소</div><code><span>GET</span> /release-records/1.4/public.txt</code></div>
          <div class="lab-actions"><a class="run-button lab-link-button" href="/release-records/1.4/public.txt" target="_blank" rel="noopener"><span class="run-label">릴리스 노트 보기 (새 탭) <span class="run-arrow">↗</span></span></a></div>
        </article>
        <article class="panel exercise-panel"><div class="exercise-title"><div><div class="eyebrow muted">RECORD</div><h2>관찰 결과</h2></div></div><p class="exercise-description">새 탭의 주소창에서 파일명을 직접 수정하세요. 찾은 문서의 검수 번호를 아래에 기록하세요.</p>
          <form @submit.prevent="verify"><label for="evidence">검수 번호</label><div class="input-row"><input id="evidence" v-model="evidence" required autocomplete="off" @input="verdict = null"><button class="run-button"><span class="run-label">확인 <span class="run-arrow">→</span></span></button></div></form>
          <div v-if="verdict" class="lab-verdict" :class="verdict.success ? 'lab-verdict-success' : 'lab-verdict-fail'" role="status"><b>{{ verdict.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b><p>{{ verdict.text }}</p></div>
        </article>
      </div>
      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>Docker 배포</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>버전 1.4 문서 자료실</b></div></article>
        <article class="panel tip-panel"><div class="tip-heading"><span>✦</span> 학습 힌트</div><p>공개 승인 목록에는 한 건만 있습니다. 각 문서가 누구를 대상으로 작성됐는지 본문에서 확인하세요.</p></article>
        <div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육 환경에서만 사용하세요.</p></div>
      </aside>
    </div>
  </div>
</template>
