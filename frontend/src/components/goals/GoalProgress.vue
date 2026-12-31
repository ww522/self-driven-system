<script setup lang="ts">
import type { Progress } from '@/types/goals'
defineProps<{ progress: Progress; large?: boolean }>()
</script>
<template>
  <div class="goal-progress" :class="{ 'goal-progress--large': large }">
    <div class="n-row">
      <span class="progress-label">{{ progress.total ? `${progress.done} / ${progress.total} 个里程碑` : '里程碑待补充' }}</span>
      <strong v-if="progress.total">{{ Math.round(progress.ratio * 100) }}<small>%</small></strong>
      <span v-else class="n-muted">暂无有效节点</span>
    </div>
    <div v-if="progress.total" class="progress-track" role="progressbar" aria-label="里程碑完成比例" :aria-valuenow="Math.round(progress.ratio * 100)" aria-valuemin="0" aria-valuemax="100">
      <span :style="{ width: `${progress.ratio * 100}%` }" />
    </div>
  </div>
</template>
<style scoped>
.progress-label { color: var(--secondary); font-size: 12px; }
strong { font-size: 18px; font-weight: 500; font-variant-numeric: tabular-nums; }
strong small { font-size: 12px; margin-left: 2px; color: var(--secondary); }
.progress-track { margin-top: 12px; height: 5px; background: #353448; border-radius: 10px; overflow: hidden; }
.progress-track span { display: block; height: 100%; background: var(--goal-color, var(--accent)); border-radius: inherit; transition: width 180ms; }
.goal-progress--large strong { font-size: 52px; letter-spacing: -.05em; }
.goal-progress--large strong small { font-size: 22px; }
.goal-progress--large .progress-track { height: 6px; margin-top: 20px; }
</style>
