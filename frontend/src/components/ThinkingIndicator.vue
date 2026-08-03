<template>
  <div class="thinking">
    <button class="thinking-head" @click="open = !open">
      <span class="dot" :class="{ live: active }"></span>
      <span class="label">{{ active ? `处理中 · 已处理 ${seconds} 秒` : `已处理 ${seconds} 秒` }}</span>
      <span class="chevron" :class="{ open }">▾</span>
    </button>
    <div v-if="open && text" class="thinking-body">{{ text }}</div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

defineProps<{
  text: string
  seconds: number
  active: boolean
}>()

const open = ref(true)
</script>

<style scoped>
.thinking {
  background: var(--wb-panel-2);
  border: 1px solid var(--wb-border);
  border-radius: 12px;
  overflow: hidden;
}
.thinking-head {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  color: var(--wb-text-soft);
  font-size: 13px;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--wb-text-soft);
}
.dot.live {
  background: var(--wb-brand);
  animation: pulse 1.2s ease-in-out infinite;
}
.label {
  flex: 1;
  text-align: left;
}
.chevron {
  transition: transform 0.2s;
}
.chevron.open {
  transform: rotate(180deg);
}
.thinking-body {
  padding: 0 14px 12px 28px;
  color: var(--wb-text-soft);
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
}
</style>
