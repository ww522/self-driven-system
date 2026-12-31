<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { ChevronLeft } from 'lucide-vue-next'
import { useGoalsStore } from '@/stores/goals'
import { goalError } from '@/api/goals'
import { useCreateIntent } from '@/composables/useCreateIntent'
import GoalDateFields from '@/components/goals/GoalDateFields.vue'
import { goalDomains, goalStatuses } from '@/types/goals'
import type { GoalInput } from '@/types/goals'

const route = useRoute()
const router = useRouter()
const store = useGoalsStore()
const editing = computed(() => route.name === 'goal-edit')
const id = computed(() => Number(route.params.id))
const error = ref('')
const ready = ref(false)
const saved = ref(false)
const initial = ref('')
const form = reactive<GoalInput>({ title: '', domain: '成长', goal_type: 'milestone', why: '', start_date: null,
  target_date: null, target_precision: 'none', status: 'planned', focus: false, sort_order: 0 })
const intent = useCreateIntent<GoalInput>('goal')
const locked = computed(() => !editing.value && !!intent.pending.value)
watch(() => route.fullPath, async () => {
  ready.value = false
  error.value = ''
  await store.load()
  if (editing.value) {
    try {
      const goal = await store.refreshGoal(id.value)
      for (const key of Object.keys(form) as (keyof GoalInput)[]) (form as Record<string, unknown>)[key] = goal[key]
    } catch (failure) { error.value = goalError(failure); return }
  } else if (intent.pending.value) Object.assign(form, intent.pending.value.payload)
  initial.value = JSON.stringify(form)
  ready.value = true
}, { immediate: true })

onBeforeRouteLeave(() => {
  if (!saved.value && ready.value && JSON.stringify(form) !== initial.value && !intent.pending.value) {
    return window.confirm('还没有保存，确定离开这次编辑吗？')
  }
})

async function submit() {
  if (store.saving) return
  error.value = ''
  const input = { ...form, title: form.title.trim(), why: form.why.trim(), start_date: form.start_date || null }
  if (!input.title) { error.value = '先给目标起一个名字。'; return }
  try {
    const pending = editing.value ? null : intent.prepare(input)
    const goal = editing.value ? await store.patch(id.value, input) : await store.create(pending!.payload, pending!.key)
    if (!editing.value) intent.clear()
    saved.value = true
    await router.replace(`/goals/${goal.id}`)
  } catch (failure) { error.value = goalError(failure); if (!editing.value) intent.rejected(failure) }
}
</script>
<template>
  <section>
    <RouterLink :to="editing ? `/goals/${id}` : '/'" class="n-back"><ChevronLeft :size="18" />{{ editing ? '返回目标' : '返回目标列表' }}</RouterLink>
    <header class="n-header"><div><div class="n-eyebrow">A direction, at your pace</div><h1>{{ editing ? '编辑目标' : '记一个目标' }}</h1><p>先写一个名字。为什么、日期，可以慢慢补。</p></div></header>
    <p v-if="!ready && !error" class="n-loading" role="status">正在读取…</p>
    <form v-if="ready" class="n-form" @submit.prevent="submit">
      <p v-if="locked" class="n-form-note" role="status">上次新建结果尚未确认。输入已保留，再次保存会确认同一请求，不会另建一条。</p>
      <p v-if="intent.storageWarning.value" class="n-form-note" role="status">{{ intent.storageWarning.value }}</p>
      <fieldset class="n-fieldset" :disabled="store.saving || locked">
        <label class="n-field"><span>目标名称</span><input id="goal-title" v-model="form.title" required maxlength="120" placeholder="我想慢慢走向什么？" autocomplete="off" /></label>
        <div class="n-fields">
          <label class="n-field"><span>领域</span><select id="goal-domain" v-model="form.domain"><option v-for="domain in goalDomains" :key="domain">{{ domain }}</option></select></label>
          <label class="n-field"><span>目标形态</span><select id="goal-type" v-model="form.goal_type"><option value="milestone">有终点的目标</option><option value="rhythm">持续投入的方向</option></select></label>
        </div>
        <label class="n-field"><span>为什么值得做 · 选填</span><textarea id="goal-why" v-model="form.why" rows="3" placeholder="留给未来的自己，一句想继续的理由。" /></label>
        <div class="n-surface n-stack">
          <label class="n-field"><span>开始日期 · 选填</span><input id="goal-start" v-model="form.start_date" type="date" /></label>
          <GoalDateFields v-model:date="form.target_date" v-model:precision="form.target_precision" prefix="goal-target" />
        </div>
        <div class="n-fields"><label class="n-field"><span>当前状态</span><select id="goal-status" v-model="form.status"><option v-for="(label, value) in goalStatuses" :key="value" :value="value">{{ label }}</option></select></label>
          <label class="n-field"><span>排列顺序 · 数字小的在前</span><input id="goal-order" v-model.number="form.sort_order" type="number" step="1" required /></label></div>
        <label class="n-checkbox"><input id="goal-focus" v-model="form.focus" type="checkbox" />设为聚焦目标<span class="n-muted">数量不限</span></label>
      </fieldset>
      <div v-if="error" class="n-error" role="alert">{{ error }}</div>
      <div class="n-form-actions"><button class="n-button" :disabled="store.saving">{{ store.saving ? '正在确认保存…' : locked ? '重试并确认保存' : '保存目标' }}</button></div>
    </form>
    <div v-else-if="error" class="n-error" role="alert">{{ error }}</div>
  </section>
</template>
