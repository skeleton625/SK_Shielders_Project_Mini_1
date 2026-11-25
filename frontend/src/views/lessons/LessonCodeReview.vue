<script setup>
import './lab-common.css'

defineProps({
  review: { type: Object, required: true },
})
</script>

<template>
  <article class="panel response-panel">
    <div class="response-heading">
      <div><div class="eyebrow muted">CODE REVIEW</div><h2>취약한 코드와 안전한 코드</h2></div>
    </div>
    <div class="lab-code-grid">
      <div>
        <div class="lab-code-label lab-code-bad">취약한 코드 ({{ review.source }})</div>
        <pre class="lab-code"><code>{{ review.before }}</code></pre>
      </div>
      <div>
        <div class="lab-code-label lab-code-good">안전한 코드 (수정 예시)</div>
        <pre class="lab-code"><code>{{ review.after }}</code></pre>
      </div>
    </div>
    <ul class="lab-defense"><li v-for="item in review.defense" :key="item">{{ item }}</li></ul>
  </article>
</template>
