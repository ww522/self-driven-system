<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { Expand, LocateFixed, RotateCw, X } from 'lucide-vue-next'
import GoalList from './GoalList.vue'
import GoalTimelineHorizontal from './GoalTimelineHorizontal.vue'
import GoalTimelineVertical from './GoalTimelineVertical.vue'
import MilestonePanel from './MilestonePanel.vue'
import { enterTimelineFullscreen, exitTimelineFullscreen, registerFullscreenExit, unregisterFullscreenExit } from '@/platform/fullscreen'
import type { Goal, Milestone } from '@/types/goals'
import type { TimeRange } from '@/composables/timeScale'

defineOptions({ inheritAttrs: false })

defineProps<{ goals: Goal[]; today: string }>()
const view = ref<'horizontal' | 'vertical' | 'list'>('horizontal')
const range = ref<TimeRange>('near')
const fullscreen = ref(false)
const rotated = ref(false)
const fullscreenMode = ref<'browser' | 'window'>('window')
const root = ref<HTMLElement>()
const chart = ref<InstanceType<typeof GoalTimelineHorizontal>>()
const selected = ref<{ goalId: number; nodeIds: number[] } | null>(null)
let previousFocus: HTMLElement | null = null
let previousOverflow = ''
let previousInert = false
let background: HTMLElement | null = null
function inspect(goal: Goal, nodes: Milestone[]) { selected.value = { goalId: goal.id, nodeIds: nodes.map(node => node.id) } }
async function openFullscreen() {
  const position = chart.value?.scrollPosition() || 0
  previousFocus = document.activeElement as HTMLElement
  previousOverflow = document.body.style.overflow
  background = document.querySelector('.sd-shell')
  previousInert = background?.inert || false
  fullscreen.value = true
  registerFullscreenExit(closeFullscreen)
  await nextTick()
  document.body.style.overflow = 'hidden'
  if (background) background.inert = true
  root.value?.focus()
  fullscreenMode.value = await enterTimelineFullscreen(root.value!)
  await nextTick()
  chart.value?.restoreScroll(position)
}
function restore(position = chart.value?.scrollPosition() || 0) {
  if (!fullscreen.value) return
  fullscreen.value = false
  rotated.value = false
  document.body.style.overflow = previousOverflow
  if (background) background.inert = previousInert
  nextTick(() => {
    chart.value?.restoreScroll(position)
    previousFocus?.focus()
  })
}
async function closeFullscreen() {
  if (!fullscreen.value) return
  const position = chart.value?.scrollPosition() || 0
  await exitTimelineFullscreen(root.value!)
  restore(position)
}
async function locateToday() {
  range.value = 'near'
  await nextTick()
  chart.value?.locateToday()
}
function fullscreenChanged() {
  if (fullscreen.value && fullscreenMode.value === 'browser' && document.fullscreenElement !== root.value) restore()
}
function keydown(event: KeyboardEvent) {
  if (!fullscreen.value || selected.value) return
  if (event.key === 'Escape') { event.preventDefault(); closeFullscreen() }
  if (event.key === 'Tab') {
    const controls = [...(root.value?.querySelectorAll<HTMLElement>('button:not(:disabled),select,a[href],[tabindex="0"]') || [])]
      .filter(control => control.getClientRects().length)
    const first = controls[0], last = controls[controls.length - 1]
    if (event.shiftKey && (document.activeElement === first || document.activeElement === root.value)) { event.preventDefault(); last?.focus() }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
  }
}
onMounted(() => document.addEventListener('fullscreenchange', fullscreenChanged))
onBeforeUnmount(() => {
  document.removeEventListener('fullscreenchange', fullscreenChanged)
  if (fullscreen.value) {
    if (root.value) exitTimelineFullscreen(root.value)
    restore()
  }
  unregisterFullscreenExit(closeFullscreen)
})
</script>
<template>
  <Teleport to="body" :disabled="!fullscreen">
    <div ref="root" v-bind="$attrs" class="goal-renderer" :class="{ 'timeline-fullscreen': fullscreen }" :role="fullscreen ? 'dialog' : undefined" :aria-modal="fullscreen ? true : undefined" :aria-label="fullscreen ? '全屏目标时间线' : undefined" :tabindex="fullscreen ? -1 : undefined" @keydown="keydown">
      <div :class="{ 'fullscreen-inner': fullscreen, 'fullscreen-inner--rotated': fullscreen && rotated }">
        <div v-if="fullscreen" class="fullscreen-title n-row"><div><h2>目标时间线</h2><p class="n-muted">{{ fullscreenMode === 'window' ? '全窗口浏览 · 可横持或左右滑动' : '全屏浏览 · 按自己的节奏走' }}</p></div><div class="n-row"><button class="n-icon-button rotate-button" aria-label="旋转画布" :aria-pressed="rotated" @click="rotated = !rotated"><RotateCw :size="19" /></button><button class="n-icon-button" aria-label="退出全屏" @click="closeFullscreen"><X :size="20" /></button></div></div>
        <div v-if="!fullscreen" class="n-tabs" aria-label="目标视图"><button v-for="item in [{ value: 'horizontal', label: '横向' }, { value: 'vertical', label: '纵向' }, { value: 'list', label: '清单' }]" :key="item.value" :aria-pressed="view === item.value" @click="view = item.value as typeof view">{{ item.label }}</button></div>
        <div v-if="view === 'horizontal'" class="timeline-tools"><label class="range-control">时间范围<select v-model="range" aria-label="时间范围"><option value="near">近期 · 前后约七个月</option><option value="month">近一个月</option><option value="year">一年</option><option value="three">三年</option><option value="all">全部日期</option></select></label><div class="timeline-actions"><button class="n-text-button" @click="locateToday"><LocateFixed :size="16" />今天</button><button v-if="!fullscreen" class="n-text-button" @click="openFullscreen"><Expand :size="16" />全屏</button></div></div>
        <GoalTimelineHorizontal v-show="view === 'horizontal'" ref="chart" :goals="goals" :today="today" :range="range" @inspect="inspect" @fit="range = 'all'" />
        <GoalTimelineVertical v-show="view === 'vertical'" :goals="goals" :today="today" @inspect="inspect" />
        <GoalList v-show="view === 'list'" :goals="goals" style="margin-top: 16px" />
        <MilestonePanel v-if="selected" :goal-id="selected.goalId" :node-ids="selected.nodeIds" @close="selected = null" />
      </div>
    </div>
  </Teleport>
</template>
<style scoped>
.goal-renderer { min-width: 0; }
.timeline-tools { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 16px 0; flex-wrap: wrap; }
.range-control { display: flex; align-items: center; gap: 10px; color: var(--muted); font-size: 11px; }
.range-control select { color: var(--secondary); background: var(--canvas); border: 0; border-radius: 10px; min-height: 44px; padding: 8px 6px; font-size: 12px; max-width: 190px; }
.timeline-actions { display: flex; align-items: center; gap: 2px; }
.timeline-actions button { font-size: 12px; }
.timeline-fullscreen { position: fixed; inset: 0; z-index: 100; overflow: hidden; background: var(--canvas); }
.fullscreen-inner { width: 100%; height: 100%; overflow-y: auto; padding: max(20px, env(safe-area-inset-top)) max(20px, env(safe-area-inset-right)) max(20px, env(safe-area-inset-bottom)) max(20px, env(safe-area-inset-left)); }
.fullscreen-title { margin-bottom: 16px; }
.fullscreen-title h2 { font-size: 22px; letter-spacing: -.03em; margin-bottom: 4px; }
.rotate-button { display: none; }
@media (orientation: portrait) {
  .rotate-button { display: flex; }
  .fullscreen-inner--rotated { position: absolute; top: 0; left: 100%; width: 100dvh; height: 100dvw; transform: rotate(90deg); transform-origin: top left; }
}
@media (max-width: 420px) { .range-control { gap: 5px; } .range-control > select { max-width: 155px; } .timeline-tools { gap: 4px; } }
</style>
