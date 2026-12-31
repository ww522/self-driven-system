import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { goalsApi, goalError } from '@/api/goals'
import type { Goal, GoalInput, GoalTimeline, MilestoneInput, MilestoneStatus } from '@/types/goals'

export const useGoalsStore = defineStore('goals', () => {
  const data = ref<GoalTimeline | null>(null)
  const loading = ref(false)
  const error = ref('')
  const saving = ref(false)
  let request: Promise<void> | null = null
  const statuses = ['active', 'planned', 'paused', 'achieved', 'archived']
  const goals = computed(() => [...(data.value?.goals ?? [])].sort((left, right) =>
    Number(right.focus) - Number(left.focus) || statuses.indexOf(left.status) - statuses.indexOf(right.status)
    || left.sort_order - right.sort_order || (right.last_progress_at || '').localeCompare(left.last_progress_at || '')
    || left.id - right.id))

  function put(goal: Goal) {
    if (!data.value) return
    const index = data.value.goals.findIndex(item => item.id === goal.id)
    if (index === -1) data.value.goals.push(goal)
    else data.value.goals[index] = goal
  }

  function load(force = false): Promise<void> {
    if (request) return request
    if (data.value && !force) return Promise.resolve()
    loading.value = true
    error.value = ''
    request = goalsApi.timeline().then(result => { data.value = result }).catch(failure => {
      error.value = goalError(failure, '暂时无法读取目标，请检查后端服务后重新加载。')
    }).finally(() => { loading.value = false; request = null })
    return request
  }

  async function refreshGoal(id: number) {
    const goal = await goalsApi.get(id)
    put(goal)
    return goal
  }

  async function write<T>(operation: () => Promise<T>): Promise<T> {
    saving.value = true
    error.value = ''
    try { return await operation() } finally { saving.value = false }
  }

  async function create(input: GoalInput, key: string) {
    return write(async () => {
      const receipt = await goalsApi.create(input, key)
      // 创建重试回原回执；进入详情前另读当前资源，避免覆盖已经推进的状态。
      return refreshGoal(receipt.id)
    })
  }

  async function patch(id: number, input: Partial<GoalInput>) {
    return write(async () => {
      const goal = await goalsApi.patch(id, input)
      put(goal)
      return goal
    })
  }

  async function addMilestone(id: number, input: MilestoneInput, key: string) {
    return write(async () => {
      const receipt = await goalsApi.addMilestone(id, input, key)
      await refreshGoal(id)
      return receipt
    })
  }

  async function patchMilestone(id: number, input: Partial<MilestoneInput> & { status?: MilestoneStatus }) {
    return write(async () => {
      const result = await goalsApi.patchMilestone(id, input)
      const goal = goals.value.find(item => item.id === result.goal_id)
      if (goal) {
        goal.milestones = goal.milestones.map(item => item.id === id ? result.milestone : item)
        goal.progress = result.progress
        goal.status = result.status
        goal.pace = null
        goal.pace_label = null
      }
      try { await refreshGoal(result.goal_id) } catch (failure) {
        error.value = '修改已保存，详情暂未刷新。请刷新后查看最新日期和节奏。'
      }
      return result
    })
  }

  async function removeMilestone(id: number) {
    return write(async () => {
      const result = await goalsApi.deleteMilestone(id)
      const goal = goals.value.find(item => item.id === result.goal_id)
      if (goal) {
        goal.milestones = goal.milestones.filter(item => item.id !== id)
        goal.progress = result.progress
        goal.status = result.status
        goal.pace = null
        goal.pace_label = null
      }
      try { await refreshGoal(result.goal_id) } catch {
        error.value = '节点已删除，详情暂未刷新，请重新加载。'
      }
    })
  }

  return { data, goals, loading, error, saving, load, create, patch, refreshGoal, addMilestone, patchMilestone, removeMilestone }
})
