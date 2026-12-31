/** 与后端契约对齐的 TS 类型（见 .trae/documents/技术架构-前端-自我驱动系统.md） */

export type Category = '生活琐事' | '个人发展' | '健康' | '关系' | '其他'
export type Priority = '高' | '中' | '低'
export type EnergyLevel = '高' | '中' | '低'
export type AvailableTime = '30分钟内' | '1-2小时' | '半天'

export interface Profile {
  id: number
  personality: string[]
  education: string
  skills: string[]
  routine: string
  interests: string[]
  living_context: string
  health_note: string
  extra_note: string
  created_at: string
  updated_at: string
}

export interface ProfileInput {
  personality: string[]
  education: string
  skills: string[]
  routine: string
  interests: string[]
  living_context: string
  health_note: string
  extra_note: string
}

export interface Stage {
  id: number
  stage_type: string
  stage_description: string
  directions: string[]
  challenges: string
  weekly_goal: string
  extra_note: string
  active: boolean
}

export interface StageInput {
  stage_type: string
  stage_description: string
  directions: string[]
  challenges: string
  weekly_goal: string
  extra_note: string
}

export interface SuggestionRequest {
  energy_level?: EnergyLevel
  available_time?: AvailableTime
  mood?: string
  user_input?: string
}

export interface TimeSlot {
  start: string
  end: string
  action: string
  minutes: number
}

export interface SuggestionItem {
  action: string
  category: Category
  estimated_minutes: number
  priority: Priority
  reason: string
  fit_reason: string
  time_slots: TimeSlot[]
  source_todo_id?: number | null
}

export interface Suggestion {
  primary: SuggestionItem
  alternatives: SuggestionItem[]
  not_recommend?: string | null
  session_id: number
}

export interface Step {
  id: number
  session_id: number
  action_title: string
  title: string
  done_when: string
  minutes: number
  status: 'pending' | 'done' | 'skipped'
}

export interface Todo {
  id: number
  title: string
  note: string
  category: Category
  priority: Priority
  estimated_minutes: number | null
  status: 'open' | 'done'
  created_at: string
  completed_at: string
}

export interface TodoInput {
  title: string
  note?: string
  category: Category
  priority: Priority
  estimated_minutes?: number | null
}

export interface DayRecord {
  date: string
  count: number
}

export interface Summary {
  today_count: number
  high_priority_open: number
  recent_days: DayRecord[]
}

// ---------- AI 追溯日志 ----------

export interface AiCallListItem {
  id: number
  session_id: number | null
  created_at: string
  call_type: 'suggestion' | 'steps'
  model: string
  prompt_tokens: number
  completion_tokens: number
  fallback_reason: string
  user_input: string
  energy_level: string
  available_time: string
  mood: string
  response_raw: string
}

export interface AiCallDetail extends AiCallListItem {
  prompt_text: string
  messages_json: string
  chosen_action: string
  feedback: string
  steps: Step[]
}
