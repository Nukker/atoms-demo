<template>
  <div class="chat">
    <div ref="scroller" class="messages">
      <template v-for="msg in messages" :key="msg.id">
        <MessageBubble :role="msg.role" :content="msg.content" />
      </template>

      <!-- Live thinking during generation -->
      <div v-if="wb.isBusy || (wb.liveThinking && wb.status === 'streaming')" class="live-block">
        <div class="avatar-line">
          <div class="avatar">A</div>
          <span class="who">Alex 工程师</span>
        </div>
        <ThinkingIndicator
          :text="wb.liveThinking"
          :seconds="wb.elapsedSeconds"
          :active="wb.isBusy"
        />
      </div>

      <!-- Error bubble -->
      <div v-if="wb.status === 'error'" class="error-bubble">
        <div class="avatar err">!</div>
        <div class="err-wrap">
          <div class="who">Alex 工程师</div>
          <div class="err-msg">生成遇到问题：{{ wb.errorMessage }}</div>
          <button class="retry" @click="$emit('retry')">重试</button>
        </div>
      </div>

      <SuggestionChips
        v-if="wb.status === 'done' && wb.suggestions.length"
        :items="wb.suggestions"
        :disabled="wb.isBusy"
        @pick="$emit('send', $event)"
      />
    </div>

    <div class="composer">
      <textarea
        v-model="draft"
        class="composer-input"
        rows="1"
        placeholder="让智能体团队实现你的想法"
        :disabled="wb.isBusy"
        @keydown.enter.exact.prevent="send"
      ></textarea>
      <button class="send" :disabled="!draft.trim() || wb.isBusy" @click="send">➤</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import MessageBubble from './MessageBubble.vue'
import ThinkingIndicator from './ThinkingIndicator.vue'
import SuggestionChips from './SuggestionChips.vue'
import { useWorkbenchStore } from '@/stores/workbench'
import type { Message } from '@/types'

const props = defineProps<{ messages: Message[] }>()
const emit = defineEmits<{ send: [text: string]; retry: [] }>()

const wb = useWorkbenchStore()
const draft = ref('')
const scroller = ref<HTMLElement | null>(null)

function send() {
  const text = draft.value.trim()
  if (!text || wb.isBusy) return
  draft.value = ''
  emit('send', text)
}

async function scrollToBottom() {
  await nextTick()
  if (scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight
}

watch(
  () => [props.messages.length, wb.liveThinking, wb.status],
  scrollToBottom,
)
</script>

<style scoped>
.chat {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--wb-panel);
  border-right: 1px solid var(--wb-border);
}
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 18px 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.live-block {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.avatar-line {
  display: flex;
  align-items: center;
  gap: 8px;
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
}
.avatar.err {
  background: #dc2626;
}
.who {
  font-size: 12px;
  color: var(--wb-text-soft);
}
.error-bubble {
  display: flex;
  gap: 10px;
}
.err-wrap {
  background: rgba(220, 38, 38, 0.1);
  border: 1px solid rgba(220, 38, 38, 0.3);
  border-radius: 12px;
  padding: 10px 13px;
}
.err-msg {
  color: #fca5a5;
  font-size: 14px;
  margin: 4px 0 8px;
}
.retry {
  padding: 5px 12px;
  border-radius: 8px;
  background: #dc2626;
  color: #fff;
  font-size: 13px;
}
.composer {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 12px;
  border-top: 1px solid var(--wb-border);
}
.composer-input {
  flex: 1;
  background: var(--wb-bg);
  border: 1px solid var(--wb-border);
  border-radius: 12px;
  color: var(--wb-text);
  padding: 11px 13px;
  font-size: 14px;
  line-height: 1.5;
  resize: none;
  outline: none;
  max-height: 120px;
}
.composer-input:focus {
  border-color: var(--wb-brand);
}
.send {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: var(--wb-brand);
  color: #fff;
  font-size: 16px;
  flex-shrink: 0;
}
.send:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>
