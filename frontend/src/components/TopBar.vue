<template>
  <header class="topbar">
    <div class="left">
      <button class="back" title="返回首页" @click="$router.push('/')">←</button>
      <span class="title">{{ title }}</span>
    </div>
    <div class="center">
      <span class="viewer-label">应用查看器</span>
      <div class="view-toggle">
        <button :class="{ active: view === 'design' }" @click="$emit('update:view', 'design')">
          设计
        </button>
        <button :class="{ active: view === 'code' }" @click="$emit('update:view', 'code')">
          代码
        </button>
      </div>
    </div>
    <div class="right">
      <button class="pill" @click="$emit('roadmap', '分享')">分享</button>
      <button class="pill" @click="$emit('roadmap', '升级')">升级</button>
      <button class="pill primary" @click="$emit('roadmap', '发布')">发布</button>
    </div>
  </header>
</template>

<script setup lang="ts">
defineProps<{
  title: string
  view: 'design' | 'code'
}>()
defineEmits<{
  'update:view': [value: 'design' | 'code']
  roadmap: [feature: string]
}>()
</script>

<style scoped>
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 52px;
  padding: 0 16px;
  background: var(--wb-panel);
  border-bottom: 1px solid var(--wb-border);
  flex-shrink: 0;
}
.left,
.right {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 220px;
}
.right {
  justify-content: flex-end;
}
.back {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  color: var(--wb-text-soft);
  font-size: 16px;
}
.back:hover {
  background: var(--wb-panel-2);
}
.title {
  color: var(--wb-text);
  font-size: 14px;
  font-weight: 600;
  max-width: 220px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.center {
  display: flex;
  align-items: center;
  gap: 12px;
}
.viewer-label {
  color: var(--wb-text-soft);
  font-size: 13px;
}
.view-toggle {
  display: flex;
  background: var(--wb-bg);
  border: 1px solid var(--wb-border);
  border-radius: 9px;
  padding: 3px;
}
.view-toggle button {
  padding: 5px 14px;
  border-radius: 7px;
  color: var(--wb-text-soft);
  font-size: 13px;
  font-weight: 500;
}
.view-toggle button.active {
  background: var(--wb-panel-2);
  color: var(--wb-text);
}
.pill {
  padding: 6px 14px;
  border-radius: 8px;
  color: var(--wb-text-soft);
  font-size: 13px;
  border: 1px solid var(--wb-border);
}
.pill:hover {
  color: var(--wb-text);
}
.pill.primary {
  background: var(--wb-brand);
  color: #fff;
  border-color: transparent;
}
</style>
