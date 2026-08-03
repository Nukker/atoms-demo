<template>
  <div class="preview">
    <div class="sub-toolbar">
      <div class="left">
        <span class="page-select">Home ▾</span>
      </div>
      <div class="right">
        <button class="tool" title="刷新" @click="refresh">↻</button>
        <button v-if="view === 'code'" class="tool copy" @click="copyCode">
          {{ copied ? '已复制' : '复制代码' }}
        </button>
      </div>
    </div>

    <div class="stage">
      <!-- Design view -->
      <template v-if="view === 'design'">
        <div v-if="!html" class="placeholder">
          <div class="ph-icon">📱</div>
          <p>{{ busy ? '正在生成你的应用…' : '暂无预览，发送需求开始生成' }}</p>
        </div>
        <div v-else class="device">
          <iframe
            :key="frameKey"
            :srcdoc="html"
            sandbox="allow-scripts"
            title="生成的应用预览"
          ></iframe>
          <span class="watermark">Made by Atoms</span>
        </div>
      </template>

      <!-- Code view -->
      <template v-else>
        <pre v-if="html" class="code"><code>{{ html }}</code></pre>
        <div v-else class="placeholder"><p>暂无代码</p></div>
      </template>

      <div v-if="busy" class="busy-overlay">
        <div class="spinner"></div>
        <span>{{ streaming ? '生成中…' : '排队中…' }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{
  html: string
  view: 'design' | 'code'
  busy: boolean
  streaming: boolean
}>()

const frameKey = ref(0)
const copied = ref(false)

function refresh() {
  frameKey.value++
}

async function copyCode() {
  try {
    await navigator.clipboard.writeText(props.html)
    copied.value = true
    setTimeout(() => (copied.value = false), 1500)
  } catch {
    /* clipboard unavailable */
  }
}
</script>

<style scoped>
.preview {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--wb-bg);
}
.sub-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 42px;
  padding: 0 14px;
  border-bottom: 1px solid var(--wb-border);
}
.page-select {
  font-size: 13px;
  color: var(--wb-text-soft);
  padding: 4px 10px;
  border: 1px solid var(--wb-border);
  border-radius: 8px;
}
.right {
  display: flex;
  gap: 8px;
}
.tool {
  padding: 5px 10px;
  border-radius: 8px;
  color: var(--wb-text-soft);
  font-size: 14px;
  border: 1px solid var(--wb-border);
}
.tool:hover {
  color: var(--wb-text);
}
.tool.copy {
  font-size: 12px;
}
.stage {
  flex: 1;
  position: relative;
  overflow: auto;
  display: grid;
  place-items: center;
  padding: 24px;
}
.placeholder {
  color: var(--wb-text-soft);
  text-align: center;
}
.ph-icon {
  font-size: 40px;
  margin-bottom: 12px;
}
.device {
  position: relative;
  width: 390px;
  max-width: 100%;
  height: 100%;
  max-height: 780px;
  background: #fff;
  border-radius: 20px;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.4);
}
.device iframe {
  width: 100%;
  height: 100%;
  border: none;
  display: block;
}
.watermark {
  position: absolute;
  right: 10px;
  bottom: 10px;
  font-size: 11px;
  color: rgba(0, 0, 0, 0.35);
  background: rgba(255, 255, 255, 0.7);
  padding: 2px 8px;
  border-radius: 999px;
  pointer-events: none;
}
.code {
  width: 100%;
  height: 100%;
  margin: 0;
  padding: 16px;
  overflow: auto;
  background: #0f0d18;
  border-radius: 12px;
  color: #c9d1d9;
  font-family: 'SF Mono', Monaco, Menlo, monospace;
  font-size: 12.5px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  align-self: stretch;
  justify-self: stretch;
}
.busy-overlay {
  position: absolute;
  top: 14px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--wb-panel-2);
  border: 1px solid var(--wb-border);
  color: var(--wb-text-soft);
  padding: 8px 16px;
  border-radius: 999px;
  font-size: 13px;
}
.spinner {
  width: 14px;
  height: 14px;
  border: 2px solid var(--wb-border);
  border-top-color: var(--wb-brand);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
</style>
