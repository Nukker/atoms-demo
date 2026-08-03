<template>
  <div :class="['msg', role]">
    <div v-if="role === 'assistant'" class="avatar">A</div>
    <div class="bubble-wrap">
      <div v-if="role === 'assistant'" class="who">Alex 工程师</div>
      <div class="bubble">{{ content }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  role: 'user' | 'assistant'
  content: string
}>()
</script>

<style scoped>
.msg {
  display: flex;
  gap: 10px;
  animation: fadeInUp 0.25s ease;
}
.msg.user {
  flex-direction: row-reverse;
}
.avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: linear-gradient(135deg, #8b7dff, #a855f7);
  color: #fff;
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: 13px;
  flex-shrink: 0;
}
.bubble-wrap {
  max-width: 82%;
}
.who {
  font-size: 12px;
  color: var(--wb-text-soft);
  margin: 0 0 4px 2px;
}
.bubble {
  padding: 10px 13px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}
.user .bubble {
  background: var(--wb-brand);
  color: #fff;
  border-bottom-right-radius: 4px;
}
.assistant .bubble {
  background: var(--wb-panel-2);
  color: var(--wb-text);
  border-bottom-left-radius: 4px;
}
</style>
