<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Check, ChevronLeft, Pause, Play, Archive, Plus, Pencil, Star, Trash2 } from 'lucide-vue-next'
import { useGoalsStore } from '@/stores/goals'
import { goalError } from '@/api/goals'
import GoalProgress from '@/components/goals/GoalProgress.vue'
import MilestoneEditor from '@/components/goals/MilestoneEditor.vue'
import { dateLabel, domainColors, goalStatuses } from '@/types/goals'
import type { Goal, Milestone, GoalStatus } from '@/types/goals'

const route = useRoute()
const store = useGoalsStore()
const id = computed(() => Number(route.params.id))
const direct = ref<Goal | null>(null)
const goal = computed(() => store.goals.find(item => item.id === id.value) || direct.value)
const loading = ref(true)
const error = ref('')
const editingNode = ref<Milestone | null>(null)
const showEditor = ref(false)
watch(id, async () => {
  direct.value = null
  loading.value = true
  error.value = ''
  await store.load()
  try { direct.value = await store.refreshGoal(id.value) } catch (failure) { error.value = goalError(failure) }
  loading.value = false
}, { immediate: true })
async function changeStatus(status: GoalStatus) {
  if (store.saving) return
  error.value = ''
  try { await store.patch(id.value, { status }) } catch (failure) { error.value = goalError(failure) }
}
async function toggleFocus() {
  if (!goal.value || store.saving) return
  try { await store.patch(id.value, { focus: !goal.value.focus }) } catch (failure) { error.value = goalError(failure) }
}
async function toggleNode(node: Milestone) {
  if (store.saving) return
  error.value = ''
  try { await store.patchMilestone(node.id, { status: node.status === 'done' ? 'pending' : 'done' }) } catch (failure) { error.value = goalError(failure) }
}
async function removeNode(node: Milestone) {
  if (store.saving || !window.confirm(`删除里程碑“${node.title}”？目标的完成比例会随之更新。`)) return
  try { await store.removeMilestone(node.id) } catch (failure) { error.value = goalError(failure) }
}
function editNode(node: Milestone | null = null) { editingNode.value = node; showEditor.value = true }
</script>
<template>
  <section :style="{ '--goal-color': goal ? domainColors[goal.domain] : 'var(--accent)' }">
    <RouterLink to="/" class="n-back"><ChevronLeft :size="18" />全部目标</RouterLink>
    <div v-if="loading && !goal" class="n-loading" role="status">正在读取目标…</div>
    <div v-if="error || store.error" class="n-error" role="alert">{{ error || store.error }}<button class="n-text-button" @click="store.load(true)">刷新目标</button></div>
    <template v-if="goal">
      <header class="n-header detail-header"><div><div class="n-badge"><i class="n-dot" />{{ goal.domain }}<span>· {{ goalStatuses[goal.status] }}</span></div><h1>{{ goal.title }}</h1></div>
        <div class="detail-header-actions"><button class="n-icon-button" :aria-label="goal.focus ? '取消聚焦' : '设为聚焦'" :aria-pressed="goal.focus" :disabled="store.saving" @click="toggleFocus"><Star :size="20" :fill="goal.focus ? 'currentColor' : 'none'" /></button><RouterLink :to="`/goals/${goal.id}/edit`" class="n-icon-button" aria-label="编辑目标"><Pencil :size="19" /></RouterLink></div>
      </header>
      <div class="detail-grid">
        <div class="n-surface detail-purpose"><p class="n-eyebrow">Why it matters</p><h2>为什么，想走向这里</h2><p>{{ goal.why || '还没有写理由。你可以先走一步，之后再补。' }}</p></div>
        <div class="n-surface detail-progress"><GoalProgress :progress="goal.progress" large /><hr class="n-divider" /><div class="n-row"><span class="n-muted">时间坐标</span><span class="detail-dates">{{ goal.start_date ? dateLabel(goal.start_date) : '开始日期未定' }}<br />{{ goal.target_date ? `预计 ${dateLabel(goal.target_date, goal.target_precision)}` : '持续 / 日期未定' }}</span></div><p v-if="goal.pace_label" class="n-caption" style="margin-top: 16px">当前节奏 · {{ goal.pace_label }}</p></div>
      </div>
      <div class="n-section-title"><h2>路上的里程碑 <span class="n-muted">{{ goal.milestones.length }}</span></h2><button class="n-text-button" :disabled="store.saving" @click="editNode()"><Plus :size="18" />添加节点</button></div>
      <div v-if="!goal.milestones.length" class="n-empty"><h2>下一步，可以很小。</h2><p>加一个可核对的节点，让方向慢慢变得具体。</p><button class="n-button n-button--secondary" @click="editNode()">添加第一个里程碑</button></div>
      <div v-else class="milestone-list">
        <div v-for="node in goal.milestones" :key="node.id" class="milestone-row" :class="{ 'milestone-row--done': node.status === 'done' }">
          <button class="milestone-check" :aria-label="`${node.status === 'done' ? '取消完成' : '完成'}里程碑：${node.title}`" :aria-pressed="node.status === 'done'" :disabled="store.saving" @click="toggleNode(node)"><span><Check v-if="node.status === 'done'" :size="16" /></span></button>
          <button class="milestone-copy" :aria-label="`编辑里程碑：${node.title}`" :disabled="store.saving" @click="editNode(node)"><h3>{{ node.title }}</h3><p v-if="node.done_when">完成标准 · {{ node.done_when }}</p><p v-if="node.note">{{ node.note }}</p><small>{{ dateLabel(node.target_date, node.target_precision) }} · {{ node.status === 'done' ? '已完成' : node.status === 'skipped' ? '已跳过' : '待推进' }}</small></button>
          <button class="n-icon-button milestone-delete" :aria-label="`删除里程碑：${node.title}`" :disabled="store.saving" @click="removeNode(node)"><Trash2 :size="16" /></button>
        </div>
      </div>
      <details class="detail-management"><summary>目标管理</summary><p class="n-caption">暂停和封存会保留所有节点，回来时可以继续。</p><div class="n-form-actions">
        <button v-if="goal.status === 'planned'" class="n-button n-button--secondary" :disabled="store.saving" @click="changeStatus('active')"><Play :size="16" />开始推进</button>
        <button v-if="['planned', 'active'].includes(goal.status)" class="n-button n-button--secondary" :disabled="store.saving" @click="changeStatus('paused')"><Pause :size="16" />先暂停</button>
        <button v-if="['paused', 'archived', 'achieved'].includes(goal.status)" class="n-button n-button--secondary" :disabled="store.saving" @click="changeStatus('active')"><Play :size="16" />{{ goal.status === 'achieved' ? '重新推进' : '恢复推进' }}</button>
        <button v-if="goal.status !== 'archived'" class="n-button n-button--secondary" :disabled="store.saving" @click="changeStatus('archived')"><Archive :size="16" />封存目标</button>
      </div></details>
      <MilestoneEditor v-if="showEditor" :goal-id="goal.id" :milestone="editingNode || undefined" @close="showEditor = false" @saved="showEditor = false" />
    </template>
  </section>
</template>
<style scoped>
.detail-header { align-items: flex-start; }
.detail-header h1 { margin-top: 16px; font-size: clamp(26px, 4vw, 36px); }
.detail-header-actions { display: flex; flex-shrink: 0; gap: 8px; }
.detail-header-actions button[aria-pressed=true] { color: var(--accent); }
.detail-grid { display: grid; gap: 16px; }
.detail-purpose { background: linear-gradient(135deg, #242035, #191923); }
.detail-purpose h2 { font-size: 16px; margin: 16px 0 12px; font-weight: 500; }
.detail-purpose > p:last-child { color: var(--secondary); font-size: 14px; line-height: 1.8; white-space: pre-wrap; }
.detail-dates { text-align: right; font-size: 13px; }
.milestone-list { background: var(--surface); border-radius: 24px; overflow: hidden; }
.milestone-row { padding: 18px 12px; display: flex; gap: 8px; align-items: flex-start; border-bottom: 1px solid var(--line); }
.milestone-row:last-child { border: 0; }
.milestone-check { display: grid; place-items: center; width: 44px; height: 44px; flex-shrink: 0; border: 0; background: transparent; }
.milestone-check > span { width: 23px; height: 23px; border: 1.5px solid var(--muted); border-radius: 50%; color: var(--canvas); display: grid; place-items: center; }
.milestone-row--done .milestone-check > span { background: var(--goal-color); border-color: var(--goal-color); }
.milestone-copy { text-align: left; flex: 1; min-width: 0; border: 0; color: var(--text); background: transparent; padding: 9px 0; }
.milestone-copy h3 { font-size: 15px; font-weight: 500; }
.milestone-copy p { font-size: 13px; color: var(--secondary); margin-top: 8px; white-space: pre-wrap; }
.milestone-copy small { display: block; margin-top: 10px; font-size: 12px; color: var(--muted); }
.milestone-delete { background: transparent; color: var(--muted); }
.detail-management { margin: 30px 0; border-top: 1px solid var(--line); padding-top: 16px; }
.detail-management summary { cursor: pointer; min-height: 44px; color: var(--secondary); font-size: 14px; }
@media (min-width: 768px) { .detail-grid { grid-template-columns: 1fr 1fr; } }
@media (max-width: 420px) { .detail-header { flex-wrap: wrap; } .detail-header-actions { margin-left: auto; } }
</style>
