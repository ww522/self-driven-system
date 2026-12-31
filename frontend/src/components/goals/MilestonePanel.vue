<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Check, X } from 'lucide-vue-next'
import type { Milestone } from '@/types/goals'
import { dateLabel } from '@/types/goals'
import { useGoalsStore } from '@/stores/goals'
import { goalError } from '@/api/goals'
import GoalProgress from './GoalProgress.vue'
const props = defineProps<{ goalId: number; nodeIds: number[] }>()
const emit = defineEmits<{ close: [] }>()
const dialog = ref<HTMLDialogElement>()
const store = useGoalsStore()
const error = ref('')
const goal = computed(() => store.goals.find(item => item.id === props.goalId))
const nodes = computed(() => goal.value?.milestones.filter(node => props.nodeIds.includes(node.id)) || [])
onMounted(() => dialog.value?.showModal())
function close() { if (!store.saving) emit('close') }
async function toggle(node: Milestone) {
  if (store.saving) return
  error.value = ''
  try { await store.patchMilestone(node.id, { status: node.status === 'done' ? 'pending' : 'done' }) }
  catch (failure) { error.value = goalError(failure) }
}
</script>
<template>
  <dialog ref="dialog" class="node-panel" aria-labelledby="node-panel-title" @cancel.prevent="close">
    <div class="n-row"><h2 id="node-panel-title">{{ !nodeIds.length ? '目标说明' : nodes.length > 1 ? '这组里程碑' : '路上的一个节点' }}</h2><button class="n-icon-button" aria-label="关闭里程碑详情" :disabled="store.saving" @click="close"><X :size="19" /></button></div>
    <p class="n-caption" style="margin: 12px 0 20px">{{ goal?.title }}</p>
    <div v-if="goal && !nodeIds.length" class="node-panel-item"><p class="n-caption">{{ goal.why || '理由可以慢慢补，先留一个方向。' }}</p><GoalProgress :progress="goal.progress" /><p class="n-caption">{{ goal.target_date ? `预计 ${dateLabel(goal.target_date, goal.target_precision)}` : '持续 / 日期未定' }}</p><p v-if="goal.pace_label" class="n-caption">当前节奏 · {{ goal.pace_label }}</p></div>
    <article v-for="node in nodes" :key="node.id" class="node-panel-item">
      <p class="n-muted">{{ dateLabel(node.target_date, node.target_precision) }} · {{ node.status === 'done' ? '已完成' : node.status === 'skipped' ? '已跳过' : '待推进' }}</p>
      <h3>{{ node.title }}</h3><p v-if="node.done_when" class="n-caption">完成标准 · {{ node.done_when }}</p><p v-if="node.note" class="n-caption">{{ node.note }}</p>
      <button class="n-button" :class="{ 'n-button--secondary': node.status === 'done' }" :disabled="store.saving" @click="toggle(node)"><Check :size="17" />{{ node.status === 'done' ? '恢复为待推进' : '标记这个节点完成' }}</button>
    </article>
    <div v-if="error" class="n-error" role="alert">{{ error }}</div>
    <RouterLink :to="`/goals/${goalId}`" class="n-text-button" @click="emit('close')">查看完整目标</RouterLink>
  </dialog>
</template>
<style scoped>
.node-panel { width: min(100%, 560px); max-width: 100%; max-height: calc(100dvh - 30px); overflow-y: auto; margin: auto auto 0; background: var(--surface); color: var(--text); border: 1px solid var(--line); border-radius: 28px 28px 0 0; padding: 24px 24px max(30px, env(safe-area-inset-bottom)); }
.node-panel::backdrop { background: #07080db8; backdrop-filter: blur(5px); }
.node-panel h2 { font-size: 21px; letter-spacing: -.025em; }
.node-panel-item { padding: 20px 0; border-top: 1px solid var(--line); display: grid; gap: 16px; }
.node-panel-item h3 { font-size: 20px; font-weight: 500; line-height: 1.6; }
.node-panel-item p { white-space: pre-wrap; }
@media (min-width: 768px) { .node-panel { margin: auto; border-radius: 28px; } }
</style>
