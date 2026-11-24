<script setup>
import { ref } from 'vue'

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
    <div class="lab-heading"><div><div class="eyebrow">HANDS-ON LAB / DIRECTORY TRAVERSAL</div>
      <h1>Directory Traversal</h1>
      <p>하나의 자료실에서 경로에 따라 달라지는 폴더 목록과 문서 본문을 확인합니다.</p></div>
      <span class="lab-badge">초급</span></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="(tab, i) in ['취약점 소개', '발생 원인', '실습']" :key="tab" class="lesson-tab" :class="{ selected: tab === section }" @click="section = tab"><span>0{{ i + 1 }}</span>{{ tab }}</button>
    </nav>
    <section v-if="section !== '실습'" class="reading-section">
      <article class="panel reading-hero"><h2>{{ section === '취약점 소개' ? 'Directory Traversal란?' : '최종 경로에 대한 권한 검사 누락' }}</h2>
        <p v-if="section === '취약점 소개'"> Directory Traversal(경로 탐색)은 사용자가 입력한 경로의 최종 위치를
        서버가 허용된 디렉터리 안으로 제한하지 않아, 공개 범위 밖의 파일이나 폴더에 접근할 수 있는 취약점입니다.</p>
        <p v-else>상위 폴더를 가리키는 경로를 처리한 뒤 서버는 최종 대상에 대한 열람 권한을 검사해야 합니다. 문서 조회와 목록 조회 모두에 같은 공개 범위를 적용하세요.</p>
      </article>
    </section>
    <div v-else class="lab-grid"><div class="lab-main">
      <article class="panel exercise-panel"><div class="exercise-title"><h2>자료실 탐색</h2><span class="method-pill">GET</span></div>
        <p class="exercise-description">공개 문서 <code>notice.txt</code>를 먼저 열어보세요. 모든 입력은 public/ 기준입니다. <code>../</code>로 상위 목록을 확인하고, 표시된 이름을 이용해 폴더나 문서를 열어보세요.</p>
        <form @submit.prevent="run"><label for="resource">자료실 경로</label>
          <div class="input-row"><input id="resource" v-model="input" autocomplete="off"><button class="primary-button" :disabled="busy">{{ busy ? '조회 중…' : '조회하기' }}</button></div>
        </form>
        <div class="request-preview"><div class="preview-label">요청 미리보기</div><code>GET /api/labs/traversal?path={{ encodeURIComponent(input) }}</code></div>
      </article>
      <div v-if="error" class="alert error-alert" role="alert">{{ error }}</div>
      <article v-if="result" class="panel response-panel" aria-live="polite"><div class="response-heading"><h2>{{ result.directory ? '폴더 목록' : '문서 본문' }}</h2><span class="response-status">200 OK</span></div>
        <div class="result-summary">{{ result.target }} <strong v-if="result.outside" class="detected">공개 범위 밖 자료 노출</strong></div>
        <p v-if="!result.directory">{{ result.content }}</p><p v-else-if="!result.content.length">빈 폴더입니다.</p><ul v-else><li v-for="entry in result.content" :key="entry">{{ entry }}</li></ul>
      </article></div>
      <aside class="lab-aside"><article class="panel info-panel"><h3>실습 정보</h3><div class="info-item"><small>공개 범위</small><b>public/</b></div><div class="info-item"><small>데이터</small><b>가상 자료실의 예시 응답</b></div></article></aside>
    </div>
  </div>
</template>
