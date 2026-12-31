<script setup lang="ts">
import { Check } from 'lucide-vue-next'
import type { Step } from '@/types'

defineProps<{
  steps: Step[]
  loading?: boolean
}>()

const emit = defineEmits<{
  (e: 'complete', stepId: number): void
}>()
</script>

<template>
  <div class="sd-steps">
    <div class="sd-steps__head">
      <span class="sd-title sd-sm">微步骤拆解</span>
      <span class="sd-xs sd-dim">每步 ≤ 15 分钟</span>
    </div>

    <div v-if="loading" class="sd-xs sd-dim sd-blink" style="padding: 12px 0">
      ▍拆解中，正在生成起步台阶…
    </div>

    <div v-else class="sd-steps__list">
      <div
        v-for="(s, i) in steps"
        :key="s.id"
        class="sd-step"
        :class="{ 'sd-step--done': s.status === 'done' }"
      >
        <span class="sd-step__idx sd-mono">{{ String(i + 1).padStart(2, '0') }}</span>
        <div class="sd-step__body">
          <p class="sd-step__title">{{ s.title }}</p>
          <p class="sd-step__done-when sd-xs sd-dim">完成标准：{{ s.done_when }}</p>
        </div>
        <span class="sd-step__time sd-mono sd-xs sd-dim">{{ s.minutes }}′</span>
        <button
          class="sd-check"
          :class="{ 'sd-check--on': s.status === 'done' }"
          :disabled="s.status === 'done'"
          @click="emit('complete', s.id)"
        >
          <Check :size="14" :stroke-width="3" />
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.sd-steps {
  padding: 14px 16px;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-radius: var(--sd-radius);
  box-shadow: var(--sd-shadow);
  margin-bottom: 14px;
}

.sd-steps__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 10px;
}

.sd-steps__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.sd-step {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: var(--sd-bg);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  transition: opacity 0.3s;
}

.sd-step--done {
  opacity: 0.55;
}

.sd-step__idx {
  font-size: 13px;
  color: var(--sd-action);
  flex: none;
}

.sd-step__body {
  flex: 1;
  min-width: 0;
}

.sd-step__title {
  font-size: 14px;
  line-height: 1.5;
}

.sd-step__done-when {
  margin-top: 2px;
}

.sd-step__time {
  flex: none;
}

.sd-check {
  flex: none;
}
</style>
