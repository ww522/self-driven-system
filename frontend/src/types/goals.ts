export type GoalDomain = '健康' | '财务' | '职业' | '关系' | '成长' | '生活'
export type GoalStatus = 'planned' | 'active' | 'achieved' | 'paused' | 'archived'
export type DatePrecision = 'day' | 'month' | 'quarter' | 'none'
export type MilestoneStatus = 'pending' | 'done' | 'skipped'

export interface MilestoneInput {
  title: string
  done_when: string
  note: string
  target_date: string | null
  target_precision: DatePrecision
  sort_order: number
}

export interface Milestone extends MilestoneInput {
  id: number
  goal_id: number
  created_at: string
  status: MilestoneStatus
  done_at: string | null
  source: string
}

export interface GoalInput {
  title: string
  domain: GoalDomain
  goal_type: 'milestone' | 'rhythm'
  why: string
  start_date: string | null
  target_date: string | null
  target_precision: DatePrecision
  status: GoalStatus
  focus: boolean
  sort_order: number
}

export interface Progress { done: number; total: number; ratio: number }

export interface Goal extends GoalInput {
  id: number
  created_at: string
  updated_at: string
  progress_mode: 'milestone'
  source: string
  source_note: string
  achieved_at: string | null
  last_progress_at: string | null
  milestones: Milestone[]
  progress: Progress
  time_ratio: number | null
  pace: number | null
  pace_label: string | null
}

export interface GoalTimeline {
  today: string
  bounds: { min: string; max: string } | null
  focus_ids: number[]
  goals: Goal[]
}

export interface MilestoneResult {
  milestone: Milestone
  goal_id: number
  progress: Progress
  status: GoalStatus
}

export const goalDomains: GoalDomain[] = ['健康', '财务', '职业', '关系', '成长', '生活']
export const goalStatuses: Record<GoalStatus, string> = {
  planned: '还没开始', active: '进行中', achieved: '已达成', paused: '已暂停', archived: '已封存',
}
export const domainColors: Record<GoalDomain, string> = {
  健康: '#55D6AE', 财务: '#E9C47D', 职业: '#78ABF8', 关系: '#E6A2B9', 成长: '#A98BF7', 生活: '#B3B3C8',
}

export function dateLabel(value: string | null, precision: DatePrecision = 'day'): string {
  if (!value || precision === 'none') return '日期未定'
  const [year, month, day] = value.split('-').map(Number)
  if (precision === 'quarter') return `${year} 年第 ${Math.ceil(month / 3)} 季度`
  if (precision === 'month') return `${year} 年 ${month} 月`
  return `${year}.${String(month).padStart(2, '0')}.${String(day).padStart(2, '0')}`
}
