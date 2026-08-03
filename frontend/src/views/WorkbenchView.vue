<template>
  <div class="workbench">
    <TopBar
      :title="wb.project?.title || '未命名应用'"
      :view="view"
      @update:view="view = $event"
      @roadmap="showToast"
    />
    <div class="body">
      <div class="pane chat-pane">
        <ChatPanel :messages="wb.messages" @send="onSend" @retry="onRetry" />
      </div>
      <div class="pane preview-pane">
        <PreviewPanel
          :html="wb.currentHtml"
          :view="view"
          :busy="wb.isBusy"
          :streaming="wb.status === 'streaming'"
        />
      </div>
    </div>

    <transition name="toast">
      <div v-if="toast" class="toast">{{ toast }}</div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TopBar from '@/components/TopBar.vue'
import ChatPanel from '@/components/ChatPanel.vue'
import PreviewPanel from '@/components/PreviewPanel.vue'
import { useWorkbenchStore } from '@/stores/workbench'

const route = useRoute()
const router = useRouter()
const wb = useWorkbenchStore()

const view = ref<'design' | 'code'>('design')
const toast = ref('')
let lastPrompt = ''

function showToast(feature: string) {
  toast.value = `「${feature}」功能在 RoadMap 中，敬请期待`
  setTimeout(() => (toast.value = ''), 2200)
}

function onSend(text: string) {
  lastPrompt = text
  wb.generate(text)
}

function onRetry() {
  if (lastPrompt) wb.generate(lastPrompt)
}

onMounted(async () => {
  const projectId = Number(route.params.projectId)
  try {
    await wb.loadProject(projectId)
  } catch {
    router.push('/')
    return
  }
  // Auto-run first generation if arriving with a prompt from home/auth.
  const initialPrompt = route.query.prompt as string | undefined
  if (initialPrompt && wb.messages.length === 0) {
    router.replace({ name: 'workbench', params: { projectId } })
    onSend(initialPrompt)
  }
})

onBeforeUnmount(() => {
  wb.stopStream()
})
</script>

<style scoped>
.workbench {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--wb-bg);
  overflow: hidden;
}
.body {
  flex: 1;
  display: grid;
  grid-template-columns: 35% 65%;
  min-height: 0;
}
.pane {
  min-height: 0;
  overflow: hidden;
}
.toast {
  position: fixed;
  bottom: 28px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--wb-panel-2);
  border: 1px solid var(--wb-border);
  color: var(--wb-text);
  padding: 11px 20px;
  border-radius: 12px;
  font-size: 14px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4);
  z-index: 50;
}
.toast-enter-active,
.toast-leave-active {
  transition: all 0.25s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translate(-50%, 10px);
}
</style>
