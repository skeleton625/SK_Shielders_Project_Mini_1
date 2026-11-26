<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import LabPractice from './LabPractice.vue'
import { loadJson, peekJson } from '../lessonCache.js'
import '../sqli/sqli.css'
import '../lab-common.css'
import './lab.css'

const props = defineProps({
  slug: { type: String, required: true },
  tab: { type: String, default: 'intro' },
  navigate: { type: Function, required: true },
})

const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

const contentUrl = `/api/labs/${props.slug}/content`

// 서버가 내려준 문구의 **굵게** 표시만 지원합니다. HTML은 먼저 이스케이프하므로 다른 태그는 글자 그대로 보입니다.
function rich(text) {
  const escaped = String(text ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  return escaped.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
}

function lessonFrom(result) {
  const body = result?.body
  if (!result?.ok || !body?.ok) throw new Error(body?.error?.message || '내용을 불러오지 못했습니다.')
  return body.data
}

// Render straight from the prefetched content when it is already here, so the page
// appears on the first frame like the other lessons instead of flashing a loading state.
const cached = peekJson(contentUrl)
const lesson = ref(cached?.ok && cached.body?.ok ? cached.body.data : null)
const loading = ref(!lesson.value)
const showLoading = ref(false) // the loading text only appears if the request is actually slow
const error = ref('')
let loadingTimer = null

// 실습이 여러 개인 레슨은 실습 탭 안에서 하나씩 고릅니다(실습이 하나면 선택 막대를 보여 주지 않습니다).
const selectedPractice = ref(null)
const practices = computed(() => lesson.value?.practices ?? (lesson.value ? [lesson.value.practice] : []))
const activePractice = computed(() => practices.value.find(item => item.id === selectedPractice.value) ?? practices.value[0])

async function load() {
  loading.value = true
  error.value = ''
  clearTimeout(loadingTimer)
  loadingTimer = setTimeout(() => { showLoading.value = true }, 300)
  try {
    lesson.value = lessonFrom(await loadJson(contentUrl))
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  } finally {
    clearTimeout(loadingTimer)
    showLoading.value = false
    loading.value = false
  }
}

onMounted(() => { if (!lesson.value) load() })
onUnmounted(() => clearTimeout(loadingTimer))
</script>

<template>
  <div class="content lab-content lab-page lab-lesson">
    <div v-if="loading"><div v-if="showLoading" class="alert">불러오는 중…</div></div>
    <div v-else-if="error" class="alert error-alert">
      {{ error }} <button type="button" class="text-button" @click="load">다시 시도</button>
    </div>

    <template v-else-if="lesson">
      <div class="lab-heading">
        <div>
          <div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> {{ lesson.short.toUpperCase() }}</div>
          <h1>{{ lesson.title }}</h1>
          <p>{{ lesson.goal ?? lesson.practice.goal }}</p>
        </div>
      </div>

      <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
        <button
          v-for="item in sections"
          :key="item.id"
          class="lesson-tab"
          :class="{ selected: tab === item.id }"
          @click="navigate(`/lessons/${slug}/${item.id}`, { scroll: false })"
        >
          <span>{{ item.number }}</span>{{ item.label }}
        </button>
      </nav>

      <section v-if="tab === 'intro'" class="reading-section">
        <article class="panel reading-hero">
          <div class="reading-kicker">01 · OVERVIEW</div>
          <h2>{{ lesson.intro.title }}</h2>
          <p v-for="(paragraph, i) in lesson.intro.paragraphs" :key="i" v-html="rich(paragraph)"></p>
        </article>
        <div class="reading-cards">
          <article v-for="card in lesson.intro.cards" :key="card.title" class="panel reading-card">
            <span class="reading-card-icon">{{ card.icon }}</span>
            <h3>{{ card.title }}</h3>
            <p v-if="card.items">
              <span v-for="item in card.items" :key="item.term" class="card-item"><b>{{ item.term }}:</b> {{ item.text }}</span>
            </p>
            <p v-else>{{ card.text }}</p>
          </article>
        </div>
      </section>

      <section v-else-if="tab === 'cause'" class="reading-section">
        <article class="panel reading-hero">
          <div class="reading-kicker">02 · ROOT CAUSE</div>
          <h2>{{ lesson.cause.title }}</h2>
          <p v-for="(paragraph, i) in lesson.cause.paragraphs" :key="i" v-html="rich(paragraph)"></p>
        </article>
        <article class="panel cause-panel">
          <div v-if="lesson.cause.causes_title" class="block-title"><span>CAUSE</span><h3>{{ lesson.cause.causes_title }}</h3></div>
          <div v-for="item in lesson.cause.causes" :key="item.label" class="cause-row">
            <span class="cause-number">{{ item.label }}</span>
            <div>
              <h3>{{ item.title }}</h3>
              <p>{{ item.text }}</p>
              <code v-if="item.code">{{ item.code }}</code>
            </div>
          </div>
        </article>
        <article v-if="lesson.cause.attack" class="panel flow-panel">
          <div class="block-title"><span>ATTACK</span><h3>{{ lesson.cause.attack.title }}</h3></div>
          <div v-for="(step, i) in lesson.cause.attack.steps" :key="i" class="flow-step">
            <span>{{ i + 1 }}</span>
            <div>
              <b>{{ step.title }}</b>
              <p>{{ step.text }}</p>
              <code v-if="step.code">{{ step.code }}</code>
            </div>
            <i v-if="i < lesson.cause.attack.steps.length - 1">↓</i>
          </div>
        </article>
      </section>

      <template v-else>
        <nav v-if="practices.length > 1" class="practice-tabs" aria-label="실습 선택">
          <button
            v-for="item in practices"
            :key="item.id"
            type="button"
            class="practice-tab"
            :class="{ selected: item.id === activePractice.id }"
            @click="selectedPractice = item.id"
          >{{ item.tab_label }}</button>
        </nav>
        <LabPractice :key="activePractice.id" :slug="slug" :practice="activePractice" />
      </template>
    </template>
  </div>
</template>
