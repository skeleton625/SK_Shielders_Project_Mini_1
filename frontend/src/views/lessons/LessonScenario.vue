<script setup>
defineProps({ title: { type: String, required: true } })
</script>

<template>
  <article class="panel objective-panel">
    <div class="panel-title">
      <span class="panel-icon" aria-hidden="true">✎</span>
      <div><h2>시나리오</h2><p>{{ title }}</p></div>
    </div>
    <p class="lesson-scenario-text"><slot /></p>
  </article>
</template>

<style scoped>
.lesson-scenario-text{margin:14px 0 0;color:#748078;font-size:16px;line-height:1.8}
.lesson-scenario-text :slotted(b){color:#33433a}
</style>
