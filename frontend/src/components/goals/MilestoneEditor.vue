<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { X } from 'lucide-vue-next'
import { useGoalsStore } from '@/stores/goals'
import { useCreateIntent } from '@/composables/useCreateIntent'
import { goalError } from '@/api/goals'
import GoalDateFields from './GoalDateFields.vue'
import type { Milestone, MilestoneInput, MilestoneStatus } from '@/types/goals'

const props = defineProps<{ goalId: number; milestone?: Milestone }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const store = useGoalsStore()
const dialog = ref<HTMLDialogElement>()
const error = ref('')
const form = reactive<MilestoneInput>({ title: '', done_when: '', note: '', target_date: null, target_precision: 'none', sort_order: 0 })
const status = ref<MilestoneStatus>(props.milestone?.status || 'pending')
const intent = useCreateIntent<MilestoneInput>(`milestone-${props.goalId}`)
const locked = computed(() => !props.milestone && !!intent.pending.value)
if (props.milestone) {
  for (const key of Object.keys(form) as (keyof MilestoneInput)[]) (form as Record<string, unknown>)[key] = props.milestone[key]
} else if (intent.pending.value) Object.assign(form, intent.pending.value.payload)
onMounted(() => dialog.value?.showModal())
function close() { if (!store.saving) emit('close') }
async function submit() {
  if (store.saving) return
  error.value = ''
  const input = { ...form, title: form.title.trim() }
  if (!input.title) { error.value = '给这个里程碑起一个名字。'; return }
  try {
    if (props.milestone) await store.patchMilestone(props.milestone.id, { ...input, status: status.value })
    else {
      const pending = intent.prepare(input)
      await store.addMilestone(props.goalId, pending.payload, pending.key)
      intent.clear()
    }
    emit('saved')
  } catch (failure) { error.value = goalError(failure); if (!props.milestone) intent.rejected(failure) }
}
</script>
<template>
  <dialog ref="dialog" class="milestone-dialog" aria-labelledby="milestone-editor-title" @cancel.prevent="close">
    <div class="n-row"><h2 id="milestone-editor-title">{{ milestone ? '编辑里程碑' : '加一个里程碑' }}</h2><button class="n-icon-button" type="button" aria-label="关闭里程碑编辑" :disabled="store.saving" @click="close"><X :size="20" /></button></div>
    <p class="n-caption" style="margin: 12px 0 24px">一个能确认完成的小节点，就足够。</p>
    <form class="n-form" @submit.prevent="submit">
      <p v-if="locked" class="n-form-note">上次保存尚未确认，将使用原请求继续确认。</p>
      <p v-if="intent.storageWarning.value" class="n-form-note">{{ intent.storageWarning.value }}</p>
      <fieldset class="n-fieldset" :disabled="store.saving || locked">
        <label class="n-field"><span>里程碑名称</span><input id="milestone-title" v-model="form.title" required maxlength="160" autofocus /></label>
        <label class="n-field"><span>怎样算完成 · 选填</span><textarea id="milestone-done-when" v-model="form.done_when" rows="2" placeholder="留下一个可以核对的结果。" /></label>
        <label class="n-field"><span>备注 · 选填</span><textarea id="milestone-note" v-model="form.note" rows="2" /></label>
        <GoalDateFields v-model:date="form.target_date" v-model:precision="form.target_precision" prefix="milestone-target" />
        <label class="n-field"><span>排列顺序</span><input id="milestone-order" v-model.number="form.sort_order" type="number" step="1" required /></label>
        <label v-if="milestone" class="n-field"><span>节点状态</span><select id="milestone-status" v-model="status"><option value="pending">待推进</option><option value="done">已完成</option><option value="skipped">已跳过</option></select></label>
      </fieldset>
      <div v-if="error" class="n-error" role="alert">{{ error }}</div>
      <button class="n-button" :disabled="store.saving">{{ store.saving ? '正在确认保存…' : locked ? '重试并确认保存' : '保存里程碑' }}</button>
    </form>
  </dialog>
</template>
<style scoped>
.milestone-dialog { margin: auto auto 0; width: min(100%, 600px); max-width: 100%; max-height: calc(100dvh - 30px); overflow-y: auto; border: 1px solid var(--line); border-radius: 28px 28px 0 0; background: var(--surface); color: var(--text); padding: 24px 24px max(32px, env(safe-area-inset-bottom)); }
.milestone-dialog::backdrop { background: #07080db8; backdrop-filter: blur(5px); }
.milestone-dialog h2 { font-size: 22px; letter-spacing: -.03em; }
@media (min-width: 768px) { .milestone-dialog { margin: auto; border-radius: 28px; } }
</style>
