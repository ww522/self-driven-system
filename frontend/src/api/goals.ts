import { http } from './index'
import type { Goal, GoalInput, GoalTimeline, Milestone, MilestoneInput, MilestoneResult, MilestoneStatus } from '@/types/goals'

// 一次获取所有生命周期状态；切视图、收纳区切换不重新拉取。
const statuses = ['planned', 'active', 'achieved', 'paused', 'archived']
const timelineQuery = statuses.map(status => `status=${status}`).join('&')

export const goalsApi = {
  timeline: () => http.get<GoalTimeline>(`/goals/timeline?${timelineQuery}`).then(result => result.data),
  get: (id: number) => http.get<Goal>(`/goals/${id}`).then(result => result.data),
  create: (data: GoalInput, key: string) => http.post<Goal>('/goals', data, {
    headers: { 'Idempotency-Key': key },
  }).then(result => result.data),
  patch: (id: number, data: Partial<GoalInput>) => http.patch<Goal>(`/goals/${id}`, data).then(result => result.data),
  archive: (id: number) => http.delete<Goal>(`/goals/${id}`).then(result => result.data),
  addMilestone: (id: number, data: MilestoneInput, key: string) => http.post<Milestone>(`/goals/${id}/milestones`, data, {
    headers: { 'Idempotency-Key': key },
  }).then(result => result.data),
  patchMilestone: (id: number, data: Partial<MilestoneInput> & { status?: MilestoneStatus }) =>
    http.patch<MilestoneResult>(`/goals/milestones/${id}`, data).then(result => result.data),
  deleteMilestone: (id: number) => http.delete<{
    deleted_id: number; goal_id: number; progress: Goal['progress']; status: Goal['status']
  }>(`/goals/milestones/${id}`).then(result => result.data),
}

export function goalError(error: unknown, fallback = '暂时无法确认保存结果，请检查服务后重试。输入仍保留。'): string {
  const failure = error as { response?: { data?: { detail?: unknown } }; message?: string }
  const detail = failure.response?.data?.detail
  return typeof detail === 'string' ? detail : fallback
}
