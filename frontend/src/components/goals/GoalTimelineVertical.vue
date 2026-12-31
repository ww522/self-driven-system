<script setup lang="ts">
import { computed } from 'vue'
import { Check } from 'lucide-vue-next'
import type { Goal, Milestone } from '@/types/goals'
import { dateLabel, domainColors } from '@/types/goals'
import GoalList from './GoalList.vue'

const props = defineProps<{ goals: Goal[]; today: string }>()
const emit = defineEmits<{ inspect: [goal: Goal, nodes: Milestone[]] }>()
const groups = computed(() => {
  const nodes = props.goals.flatMap(goal => goal.milestones.filter(node => node.target_date).map(node => ({ goal, node })))
    .sort((left, right) => left.node.target_date!.localeCompare(right.node.target_date!) || left.node.sort_order - right.node.sort_order || left.node.id - right.node.id)
  const months = new Map<string, typeof nodes>()
  for (const item of nodes) {
    const month = item.node.target_date!.slice(0, 7)
    months.set(month, [...(months.get(month) || []), item])
  }
  return [...months].map(([month, items]) => ({ month, items }))
})
const withoutDates = computed(() => props.goals.filter(goal => goal.milestones.some(node => !node.target_date)))
const withoutNodes = computed(() => props.goals.filter(goal => !goal.milestones.length))
</script>
<template>
  <div class="vertical-timeline">
    <p class="vertical-today">今天 <strong>{{ dateLabel(today) }}</strong><span />按月回看路上的节点</p>
    <section v-for="group in groups" :key="group.month" class="flow-group">
      <h3>{{ group.month.slice(0, 4) }} 年 {{ Number(group.month.slice(5)) }} 月</h3>
      <button v-for="{ goal, node } in group.items" :key="node.id" class="flow-node" :style="{ '--goal-color': domainColors[goal.domain] }" :aria-label="`查看里程碑：${node.title}`" @click="emit('inspect', goal, [node])">
        <span class="flow-node-dot" :class="{ 'is-done': node.status === 'done' }"><Check v-if="node.status === 'done'" :size="12" /></span>
        <span class="flow-copy"><strong>{{ node.title }}</strong><span>{{ goal.title }}</span><small>{{ dateLabel(node.target_date, node.target_precision) }} · {{ node.status === 'done' ? '已完成' : node.status === 'skipped' ? '已跳过' : '待推进' }}</small></span>
      </button>
    </section>
    <section v-if="withoutDates.length" class="flow-group"><h3>日期未定</h3>
      <template v-for="goal in withoutDates" :key="goal.id">
        <button v-for="node in goal.milestones.filter(item => !item.target_date)" :key="node.id" class="flow-node" :style="{ '--goal-color': domainColors[goal.domain] }" :aria-label="`查看里程碑：${node.title}`" @click="emit('inspect', goal, [node])">
          <span class="flow-node-dot" :class="{ 'is-done': node.status === 'done' }"><Check v-if="node.status === 'done'" :size="12" /></span>
          <span class="flow-copy"><strong>{{ node.title }}</strong><span>{{ goal.title }}</span><small>{{ node.status === 'done' ? '已完成' : node.status === 'skipped' ? '已跳过' : '等待你决定日期' }}</small></span>
        </button>
      </template>
    </section>
    <section v-if="withoutNodes.length" class="flow-group"><h3>里程碑待补充</h3><GoalList :goals="withoutNodes" /></section>
  </div>
</template>
<style scoped>
.vertical-today { position: sticky; top: 0; z-index: 4; background: var(--canvas); padding: 16px 0; display: flex; align-items: center; gap: 10px; font-size: 11px; color: var(--muted); }
.vertical-today strong { color: var(--accent); font-weight: 500; white-space: nowrap; }
.vertical-today > span { flex: 1; height: 1px; background: #a98bf750; }
.flow-group { margin: 12px 0 28px; }
.flow-group h3 { margin: 20px 0 16px; font-size: 14px; font-weight: 500; color: var(--secondary); }
.flow-node { display: flex; position: relative; width: 100%; align-items: flex-start; gap: 20px; padding: 18px 20px; min-height: 100px; border: 0; border-bottom: 1px solid var(--line); color: var(--text); text-align: left; background: var(--surface); }
.flow-node:last-child { border-radius: 0 0 20px 20px; border-bottom: 0; }
.flow-node:first-of-type { border-radius: 20px 20px 0 0; }
.flow-node-dot { width: 18px; height: 18px; margin-top: 5px; border: 1.5px solid var(--goal-color); border-radius: 50%; display: grid; place-items: center; flex-shrink: 0; }
.flow-node-dot.is-done { background: var(--goal-color); color: var(--canvas); }
.flow-copy { display: grid; gap: 8px; min-width: 0; }
.flow-copy strong { font-weight: 500; font-size: 15px; }
.flow-copy > span { color: var(--secondary); font-size: 12px; }
.flow-copy small { color: var(--muted); font-size: 11px; }
</style>
