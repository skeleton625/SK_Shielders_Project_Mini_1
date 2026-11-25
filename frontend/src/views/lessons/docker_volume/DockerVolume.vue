<script setup>
import { ref } from 'vue'
defineProps({ page: String })
defineEmits(['navigate'])
const base = '/api/lessons/docker_volume'
const lesson = ref(null)
const query = ref('예매')
const scope = ref('public')
const rows = ref([])
const sent = ref('')
const result = ref(null)
const status = ref(0)
const error = ref('')
const busy = ref(false)
async function load() {
  try {
    const r = await fetch(base)
    if (!r.ok) throw new Error()
    lesson.value = (await r.json()).data
    error.value = ''
  } catch { error.value = '실습 정보를 불러오지 못했습니다.' }
}
load()
async function run(url, searching) {
  busy.value = true
  result.value = null
  error.value = ''
  if (searching) rows.value = []
  sent.value = url
  try {
    const r = await fetch(url)
    status.value = r.status
    result.value = await r.json()
    if (searching && r.ok) rows.value = result.value.data.rows
  } catch { error.value = '서버 연결을 확인한 뒤 다시 시도하세요.' }
  finally { busy.value = false }
}
function search() {
  const params = new URLSearchParams({q: query.value, scope: scope.value})
  run(base + '/search?' + params, true)
}
</script>
<template>
  <section class="content lab-content">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> DOCKER VOLUME</div><h1>Docker 볼륨 백업 노출</h1><p>공개 자료실에서 가상 정산 백업의 열람 범위와 실제 응답을 비교합니다.</p></div><span class="lab-badge"><span></span> 초급 · 5분</span></div>
    <p v-if="error" role="alert">{{ error }} <button v-if="!lesson" @click="load">다시 시도</button></p>
    <template v-if="lesson">
      <nav class="lesson-tabs" aria-label="취약점 학습 섹션"><button v-for="(tab, i) in lesson.manifest.pages" :key="tab.id" class="lesson-tab" :class="{selected:page === tab.id}" @click="$emit('navigate','/lessons/docker_volume/' + tab.id)"><span>0{{ i + 1 }}</span>{{ tab.title }}</button></nav>
      <section v-if="page === 'intro'" class="reading-section"><article class="panel reading-hero"><div class="reading-kicker">01 / OVERVIEW</div><h2>Docker 볼륨 백업 노출이란?</h2><p>컨테이너가 읽을 수 있는 백업 문서가 공개 자료실의 검색 결과에 섞이면 일반 방문자도 운영팀 자료를 읽을 수 있습니다.</p><p>{{ lesson.content.intro }}</p></article><div class="reading-cards">
        <article class="panel reading-card"><span class="reading-card-icon" aria-hidden="true">⌕</span><h3>무엇이 노출될 수 있나요?</h3><p>이 사례에서는 운영팀 전용 가상 정산 백업의 제목과 본문이 응답에 포함될 수 있습니다.</p></article>
        <article class="panel reading-card"><span class="reading-card-icon" aria-hidden="true">↗</span><h3>왜 알아야 하나요?</h3><p>볼륨을 읽기 전용으로 연결해도 서비스는 문서를 읽을 수 있습니다. 검색 결과와 문서 상세 화면에서 각각 열람 범위를 확인해야 합니다.</p></article>
      </div>
      <div class="reading-callout"><span>학습 범위</span><p>공개 안내문과 가상 정산 문서를 사용하는 자료실 사례입니다. 실습 결과는 화면에 표시된 요청과 응답을 기준으로 확인합니다.</p></div></section>
<section v-else-if="page === 'cause'" class="reading-section"><article class="panel reading-hero"><div class="reading-kicker">02 / ROOT CAUSE</div><h2>공개 자료실이 백업까지 읽을 수 있습니다</h2><p>{{ lesson.content.cause }}</p></article><article class="panel cause-panel"><div class="cause-row"><span class="cause-number">A</span><div><h3>서비스에 연결된 자료 범위</h3><p>공개 자료를 제공하는 서비스에 백업까지 연결하면 서비스가 읽을 수 있는 문서가 늘어납니다.</p></div></div>
<div class="cause-row"><span class="cause-number">B</span><div><h3>열람 권한 확인 누락</h3><p>화면에 표시된 자료 구분만으로는 방문자의 권한을 확인할 수 없습니다.</p></div></div></article>
<div class="reading-callout defense-callout"><span>안전한 처리</span><p>공개 서비스에는 필요한 자료만 연결하고 서버에서 문서마다 열람 권한을 확인합니다.</p></div></section>
      <div v-else class="lab-grid"><div class="lab-main"><article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>공개 범위와 실제 응답을 비교하세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>공개 안내문을 확인합니다.</p></div><div><span>02</span><p>자료의 공개 범위를 읽습니다.</p></div><div><span>03</span><p>응답 본문과 열람 대상을 비교합니다.</p></div></div></article>
        <article class="panel exercise-panel"><div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>공개 자료실</h2></div><span class="method-pill">GET</span></div>
          <p>일반 방문자로 공개 안내문을 검색하세요. 문서에서 단서를 찾으면 요청의 자료 범위를 직접 편집해 다시 검색하세요. 모든 문서는 실습용 예시입니다.</p>
          <form @submit.prevent="search">
            <label for="query">검색어 (q)</label><div class="input-row"><input id="query" v-model="query" required maxlength="80"></div>
            <label for="scope">자료 범위 (scope)</label><div class="input-row"><input id="scope" v-model="scope" required maxlength="40"><button class="primary-button" :disabled="busy">요청 전송</button></div>
          </form>
          <ul><li v-for="row in rows" :key="row.id"><button :disabled="busy" @click="run(base + '/exhibit/' + row.id, false)">{{ row.title }}</button> {{ row.label }}</li></ul>
        </article>
        <article v-if="result" class="panel response-panel" aria-live="polite">
          <h2>HTTP {{ status }}</h2><code>GET {{ sent }}</code>
          <template v-if="result.ok"><p><strong v-if="result.evaluation.success">실습 성공 / </strong>{{ result.evaluation.reason }}</p>
            <template v-if="result.data.body"><h3>{{ result.data.title }}</h3><p>{{ result.data.label }}</p><pre>{{ result.data.body }}</pre></template>
          </template><p v-else>{{ result.error.message }}</p>
          <details><summary>응답 본문</summary><pre>{{ JSON.stringify(result,null,2) }}</pre></details>
        </article>
      </div><aside class="lab-aside"><article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>컨테이너 설정</b></div><div class="info-item"><small>요청 방식</small><b>HTTP GET</b></div><div class="info-item"><small>대상 기능</small><b>공개 자료실</b></div></article><article class="panel tip-panel"><div class="tip-heading">학습 힌트</div><p>문서에 표시된 열람 대상과 현재 방문자 역할을 비교하세요.</p></article></aside></div>
    </template>
  </section>
</template>
