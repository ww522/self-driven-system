<script setup lang="ts">
import { ChevronRight, Star } from 'lucide-vue-next'
import GoalProgress from './GoalProgress.vue'
import { dateLabel, domainColors, goalStatuses } from '@/types/goals'
import type { Goal } from '@/types/goals'
defineProps<{ goals: Goal[] }>()
</script>
<template>
  <div class="goal-list">
    <RouterLink v-for="goal in goals" :key="goal.id" :to="`/goals/${goal.id}`" class="goal-list-row" :style="{ '--goal-color': domainColors[goal.domain] }">
      <div class="goal-list-copy">
        <div class="n-row"><span class="n-badge"><i class="n-dot" />{{ goal.domain }}<span class="list-status">{{ goalStatuses[goal.status] }}</span></span><Star v-if="goal.focus" :size="15" class="focus-star" aria-label="聚焦目标" /></div>
        <h3>{{ goal.title }}</h3>
        <p v-if="goal.why" class="goal-why">{{ goal.why }}</p>
        <GoalProgress :progress="goal.progress" />
        <p class="goal-date">{{ goal.target_date ? `预计 ${dateLabel(goal.target_date, goal.target_precision)}` : '持续 / 日期未定' }}</p>
        <p v-if="goal.pace_label" class="goal-date">当前节奏 · {{ goal.pace_label }}</p>
      </div>
      <ChevronRight :size="18" class="goal-chevron" />
    </RouterLink>
  </div>
</template>
<style scoped>
.goal-list { border-radius: 24px; background: var(--surface); overflow: hidden; }
.goal-list-row { padding: 24px; display: flex; gap: 16px; align-items: center; border-bottom: 1px solid var(--line); transition: background 120ms; }
.goal-list-row:last-child { border-bottom: 0; }
.goal-list-row:hover { background: #ffffff03; }
.goal-list-copy { flex: 1; min-width: 0; }
.goal-list-copy h3 { font-size: 19px; letter-spacing: -.025em; line-height: 1.5; font-weight: 550; margin: 12px 0; }
.goal-why { font-size: 13px; color: var(--secondary); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; margin-bottom: 18px; }
.goal-date { font-size: 12px; color: var(--muted); margin-top: 12px; }
.goal-chevron { color: var(--muted); }
.list-status { color: var(--muted); margin-left: 6px; }
.focus-star { color: var(--accent); }
</style>
