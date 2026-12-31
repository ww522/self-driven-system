<script setup lang="ts">
import { computed } from 'vue'

defineProps<{
  todayCount: number
  highOpen: number
  tick?: number // 完成数变化时自增，触发数字跳动
}>()

const stamp = computed(() => {
  const d = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `SESSION ${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
})
</script>

<template>
  <div class="sd-hud">
    <div class="sd-hud__block">
      <span
        class="sd-hud__num sd-done-c"
        :key="tick"
        style="animation: sd-tick 0.3s ease 1"
      >{{ todayCount }}</span>
      <span class="sd-hud__label">今日完成</span>
    </div>
    <div class="sd-hud__divider" />
    <div class="sd-hud__block">
      <span class="sd-hud__num sd-action-c">{{ highOpen }}</span>
      <span class="sd-hud__label">高优待办</span>
    </div>
    <div class="sd-hud__stamp sd-mono">{{ stamp }}<span class="sd-hud__caret" /></div>
  </div>
</template>

<style scoped>
.sd-hud {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  margin-bottom: 16px;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-radius: var(--sd-radius);
  box-shadow: var(--sd-shadow);
  overflow: hidden;
}

.sd-hud__block {
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.sd-hud__num {
  font-family: var(--sd-font-mono);
  font-size: 24px;
  font-weight: 700;
  line-height: 1;
  display: inline-block;
}

.sd-hud__label {
  font-size: 12px;
  color: var(--sd-text-dim);
}

.sd-hud__divider {
  width: 1px;
  height: 20px;
  background: var(--sd-border);
}

.sd-hud__stamp {
  margin-left: auto;
  font-size: 11px;
  color: var(--sd-text-dim);
  letter-spacing: 0.04em;
  white-space: nowrap;
}

.sd-hud__caret {
  display: inline-block;
  width: 7px;
  height: 12px;
  margin-left: 3px;
  background: var(--sd-action);
  vertical-align: -1px;
  animation: sd-blink 1.2s ease infinite;
}
</style>
