<script setup>
import { onMounted, ref } from 'vue'
import LabPractice from './LabPractice.vue'
import '../sqli/sqli.css'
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

const lesson = ref(null)
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const response = await fetch(`/api/labs/${props.slug}/content`)
    const body = await response.json().catch(() => null)
    if (!response.ok || !body || !body.ok) {
      throw new Error(body?.error?.message || '내용을 불러오지 못했습니다.')
    }
    lesson.value = body.data
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="content lab-content lab-lesson">
    <div v-if="loading" class="alert">불러오는 중…</div>
    <div v-else-if="error" class="alert error-alert">
      {{ error }} <button type="button" class="text-button" @click="load">다시 시도</button>
    </div>

    <template v-else-if="lesson">
      <div class="lab-heading">
        <div>
          <div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> {{ lesson.short.toUpperCase() }}</div>
          <h1>{{ lesson.title }}</h1>
          <p>{{ lesson.practice.goal }}</p>
        </div>
        <span class="lab-badge"><span></span> 초급</span>
      </div>

      <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
        <button
          v-for="item in sections"
          :key="item.id"
          class="lesson-tab"
          :class="{ selected: tab === item.id }"
          @click="navigate(`/lessons/${slug}/${item.id}`)"
        >
          <span>{{ item.number }}</span>{{ item.label }}
        </button>
      </nav>

      <section v-if="tab === 'intro'" class="reading-section">
        <article class="panel reading-hero">
          <div class="reading-kicker">01 · OVERVIEW</div>
          <h2>{{ lesson.intro.title }}</h2>
          <p v-for="(paragraph, i) in lesson.intro.paragraphs" :key="i">{{ paragraph }}</p>
        </article>
        <div class="reading-cards">
          <article v-for="card in lesson.intro.cards" :key="card.title" class="panel reading-card">
            <span class="reading-card-icon">{{ card.icon }}</span>
            <h3>{{ card.title }}</h3>
            <p>{{ card.text }}</p>
          </article>
        </div>
        <div class="reading-callout"><span>{{ lesson.intro.callout.label }}</span><p>{{ lesson.intro.callout.text }}</p></div>
      </section>

      <section v-else-if="tab === 'cause'" class="reading-section">
        <article class="panel reading-hero">
          <div class="reading-kicker">02 · ROOT CAUSE</div>
          <h2>{{ lesson.cause.title }}</h2>
          <p v-for="(paragraph, i) in lesson.cause.paragraphs" :key="i">{{ paragraph }}</p>
        </article>
        <article class="panel cause-panel">
          <div v-for="item in lesson.cause.causes" :key="item.label" class="cause-row">
            <span class="cause-number">{{ item.label }}</span>
            <div>
              <h3>{{ item.title }}</h3>
              <p>{{ item.text }}</p>
              <code v-if="item.code">{{ item.code }}</code>
            </div>
          </div>
        </article>
        <div class="reading-callout defense-callout"><span>{{ lesson.cause.defense.label }}</span><p>{{ lesson.cause.defense.text }}</p></div>
      </section>

      <LabPractice v-else :slug="slug" :practice="lesson.practice" />
    </template>
  </div>
</template>
