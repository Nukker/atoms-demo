<template>
  <div v-if="items.length" class="chips">
    <button
      v-for="(item, i) in items"
      :key="i"
      class="chip"
      :disabled="disabled"
      @click="$emit('pick', item)"
    >
      <span class="plus">＋</span>{{ item }}
    </button>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  items: string[]
  disabled?: boolean
}>()
defineEmits<{ pick: [value: string] }>()
</script>

<style scoped>
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  animation: fadeInUp 0.25s ease;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 12px;
  border-radius: 999px;
  background: var(--wb-panel-2);
  border: 1px solid var(--wb-border);
  color: var(--wb-text);
  font-size: 13px;
}
.chip:hover:not(:disabled) {
  border-color: var(--wb-brand);
  color: var(--wb-brand);
}
.chip:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.plus {
  color: var(--wb-brand);
  font-weight: 700;
}
</style>
