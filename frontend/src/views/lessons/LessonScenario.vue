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
.lesson-scenario-text{margin:14px 0 0;padding:12px 14px;border-radius:7px;background:#f7f9f8;color:#5f6d65;font-size:13px;line-height:1.8}
.lesson-scenario-text :slotted(b){color:#33433a}
</style>
