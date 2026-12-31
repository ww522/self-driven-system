<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ArrowLeftRight } from 'lucide-vue-next'
import { createTimeScale } from '@/composables/timeScale'
import type { TimeRange } from '@/composables/timeScale'
import { dateLabel, domainColors, goalStatuses } from '@/types/goals'
import type { Goal, Milestone } from '@/types/goals'
import GoalList from './GoalList.vue'

const props = defineProps<{ goals: Goal[]; today: string; range: TimeRange }>()
const emit = defineEmits<{ inspect: [goal: Goal, nodes: Milestone[]]; fit: [] }>()
const scroll = ref<HTMLElement>()
const viewportWidth = ref(320)
let resize: ResizeObserver | undefined
const bounds = computed(() => {
  const dates = props.goals.flatMap(goal => [goal.start_date, goal.target_date, ...goal.milestones.map(item => item.target_date)]).filter(Boolean).sort()
  return dates.length ? { min: dates[0], max: dates[dates.length - 1] } : null
})
const scale = computed(() => createTimeScale(props.today, props.range, Math.max(1, viewportWidth.value - 176), bounds.value))
const dated = computed(() => props.goals.filter(goal => goal.start_date && goal.target_date))
const ongoing = computed(() => props.goals.filter(goal => !goal.start_date || !goal.target_date))
onMounted(() => {
  resize = new ResizeObserver(entries => { viewportWidth.value = entries[0].contentRect.width })
  if (scroll.value) resize.observe(scroll.value)
})
onBeforeUnmount(() => resize?.disconnect())
function groups(goal: Goal) {
  const grouped = new Map<string, Milestone[]>()
  for (const node of goal.milestones) {
    if (node.target_date && scale.value.contains(node.target_date)) {
      grouped.set(node.target_date, [...(grouped.get(node.target_date) || []), node])
    }
  }
  return [...grouped].map(([date, nodes]) => ({ date, nodes }))
}
function outside(goal: Goal) { return goal.target_date! < scale.value.start || goal.start_date! > scale.value.end }
function undated(goal: Goal) { return goal.milestones.filter(node => !node.target_date) }
function interval(goal: Goal) {
  const first = scale.value.x(goal.start_date!)
  const last = scale.value.x(goal.target_date!)
  const clipped = Math.max(0, first)
  return { left: clipped + 24, hitWidth: Math.max(44, Math.min(scale.value.width, last) - clipped),
    offset: first - clipped, length: Math.max(2, last - first) }
}
function locateToday() {
  if (scroll.value && scale.value.todayX !== null) {
    scroll.value.scrollTo({ left: Math.max(0, scale.value.todayX + 152 - scroll.value.clientWidth / 2), behavior: 'auto' })
  }
}
function scrollPosition() { return scroll.value?.scrollLeft || 0 }
function restoreScroll(position: number) { if (scroll.value) scroll.value.scrollLeft = position }
defineExpose({ locateToday, scrollPosition, restoreScroll })
</script>
<template>
  <div>
    <div v-if="dated.length" ref="scroll" class="timeline-scroll n-scroll-region" tabindex="0" aria-label="横向目标时间线，可左右滚动">
      <div class="timeline-board" :style="{ width: `${scale.width + 176}px`, '--plot-width': `${scale.width + 48}px` }">
        <div class="timeline-axis"><div class="lane-name axis-label">长期坐标</div><div class="lane-plot axis-plot">
          <span v-for="tick in scale.ticks" :key="tick.date" class="axis-tick" :style="{ left: `${tick.x + 24}px` }">{{ tick.label }}</span>
          <div v-if="scale.todayX !== null" class="today-line" :style="{ left: `${scale.todayX + 24}px` }"><span>今天</span></div>
        </div></div>
        <div v-for="goal in dated" :key="goal.id" class="timeline-lane" :style="{ '--goal-color': domainColors[goal.domain] }">
          <div class="lane-name"><RouterLink :to="`/goals/${goal.id}`" :title="goal.title"><strong>{{ goal.title }}</strong><small><i class="n-dot" />{{ goal.domain }} · {{ goalStatuses[goal.status] }}</small><small>{{ goal.progress.total ? `${goal.progress.done}/${goal.progress.total} · ${Math.round(goal.progress.ratio * 100)}%` : '里程碑待补充' }}</small></RouterLink>
            <button v-if="undated(goal).length" class="undated-button" @click="emit('inspect', goal, undated(goal))">日期未定 · {{ undated(goal).length }}</button>
          </div>
          <div class="lane-plot">
            <div class="lane-span-clip"><button v-if="!outside(goal)" class="timeline-span-button" :style="{ left: `${interval(goal).left}px`, width: `${interval(goal).hitWidth}px` }" :aria-label="`查看目标说明：${goal.title}`" :title="`${goal.title} · ${goalStatuses[goal.status]}\n${goal.why}\n预计 ${dateLabel(goal.target_date, goal.target_precision)} · ${goal.progress.done}/${goal.progress.total} 个节点`" @click="emit('inspect', goal, [])"><span class="goal-time-span" :class="[`precision-${goal.target_precision}`, { planned: goal.status === 'planned' }]" :style="{ left: `${interval(goal).offset}px`, width: `${interval(goal).length}px` }"><span v-if="goal.progress.total" class="span-fill" :style="{ width: `${goal.progress.ratio * 100}%` }" /></span></button></div>
            <i v-for="tick in scale.ticks" :key="tick.date" class="lane-grid" :style="{ left: `${tick.x + 24}px` }" />
            <div v-if="scale.todayX !== null" class="today-line" :style="{ left: `${scale.todayX + 24}px` }" />
            <button v-for="group in groups(goal)" :key="group.date" class="timeline-node" :class="{ 'timeline-node--done': group.nodes.every(node => node.status === 'done') }" :style="{ left: `${scale.x(group.date) + 24}px` }" :title="group.nodes.map(node => `${node.title} · ${dateLabel(node.target_date, node.target_precision)}`).join('\n')" :aria-label="group.nodes.length === 1 ? `查看里程碑：${group.nodes[0].title}` : `查看同日的 ${group.nodes.length} 个里程碑：${goal.title}`" @click="emit('inspect', goal, group.nodes)"><span>{{ group.nodes.length > 1 ? group.nodes.length : '' }}</span></button>
            <div class="lane-caption"><span>{{ dateLabel(goal.target_date, goal.target_precision) }}</span><button v-if="outside(goal) || goal.start_date! < scale.start || goal.target_date! > scale.end" class="range-fit" @click="emit('fit')"><ArrowLeftRight :size="14" />{{ outside(goal) ? '在当前范围之外 · 查看全部' : '跨度超出范围 · 查看全部' }}</button></div>
          </div>
        </div>
      </div>
    </div>
    <p v-if="dated.length" class="timeline-legend"><span><i />填充是里程碑完成比例</span><span>竖线是今天 · 可左右滑动</span></p>
    <section v-if="ongoing.length" class="ongoing-section"><h3>持续 / 日期待补充 <span>{{ ongoing.length }}</span></h3><p class="n-caption">不必为每个方向设截止日。缺少起止日期时，先留在这里。</p><GoalList :goals="ongoing" /></section>
  </div>
</template>
<style scoped>
.timeline-scroll { background: var(--surface); border-radius: 24px; border: 1px solid var(--line); }
.timeline-board { min-width: 100%; }
.timeline-axis, .timeline-lane { display: grid; grid-template-columns: 128px var(--plot-width); }
.timeline-axis { height: 60px; }
.lane-name { position: sticky; left: 0; z-index: 3; background: var(--surface); border-right: 1px solid var(--line); padding: 17px 14px; }
.axis-label { color: var(--muted); font-size: 11px; display: flex; align-items: center; }
.lane-name strong { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; line-height: 1.6; font-size: 13px; font-weight: 500; }
.lane-name small { display: flex; align-items: center; gap: 5px; font-size: 10px; color: var(--muted); margin-top: 8px; }
.lane-name .n-dot { width: 4px; height: 4px; }
.lane-plot { position: relative; min-width: 0; }
.axis-tick { position: absolute; bottom: 14px; font-size: 11px; color: var(--muted); transform: translateX(-50%); white-space: nowrap; }
.timeline-lane { min-height: 160px; border-top: 1px solid var(--line); }
.lane-grid { position: absolute; top: 0; bottom: 0; width: 1px; background: #ffffff05; pointer-events: none; }
.today-line { position: absolute; top: 0; bottom: 0; width: 1px; background: #a98bf766; z-index: 1; pointer-events: none; }
.today-line > span { position: absolute; top: 5px; transform: translateX(-50%); padding: 2px 7px; border-radius: 6px; background: var(--accent-soft); color: var(--accent); font-size: 10px; white-space: nowrap; }
.lane-span-clip { position: absolute; inset: 0; overflow: hidden; }
.timeline-span-button { position: absolute; top: 39px; height: 44px; border: 0; padding: 0; background: transparent; z-index: 1; }
.goal-time-span { display: block; position: absolute; top: 15px; left: 0; height: 13px; border-radius: 5px; border: 1px solid var(--goal-color); background: #353448; overflow: hidden; }
.goal-time-span.planned { border-style: dashed; background: #212331; }
.span-fill { display: block; height: 100%; background: var(--goal-color); opacity: .75; transition: width 180ms; }
.precision-month { mask-image: linear-gradient(to right, #000 calc(100% - 8px), transparent); }
.precision-quarter { mask-image: linear-gradient(to right, #000 calc(100% - 16px), transparent); border-style: dashed; }
.timeline-node { width: 44px; height: 44px; padding: 0; position: absolute; top: 39px; transform: translateX(-50%); border: 0; background: transparent; z-index: 2; display: grid; place-items: center; color: var(--goal-color); }
.timeline-node > span { width: 15px; height: 15px; border: 2px solid var(--goal-color); border-radius: 50%; background: var(--surface); display: grid; place-items: center; font-size: 9px; font-weight: 600; }
.timeline-node--done > span { background: var(--goal-color); color: var(--canvas); }
.lane-caption { position: absolute; top: 90px; left: 24px; right: 24px; display: flex; align-items: center; gap: 16px; color: var(--muted); font-size: 11px; }
.range-fit { display: inline-flex; align-items: center; gap: 6px; border: 0; background: transparent; color: var(--accent); min-height: 44px; font-size: 11px; }
.undated-button { background: transparent; color: var(--accent); font-size: 10px; border: 0; min-height: 44px; text-align: left; }
.timeline-legend { display: flex; flex-wrap: wrap; gap: 8px 16px; color: var(--muted); font-size: 11px; margin: 14px 2px; }
.timeline-legend > span { display: flex; align-items: center; gap: 6px; }
.timeline-legend i { width: 12px; height: 4px; border-radius: 2px; background: var(--accent); }
.ongoing-section { margin-top: 28px; }
.ongoing-section h3 { font-size: 15px; font-weight: 500; margin-bottom: 8px; }
.ongoing-section h3 span { color: var(--muted); font-size: 12px; margin-left: 6px; }
.ongoing-section > p { margin-bottom: 16px; }
</style>
