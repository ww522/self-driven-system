/** 会话 store：当前建议、步骤拆解、完成打卡。 */
import { defineStore } from 'pinia'
import { api } from '@/api'
import type { Suggestion, SuggestionRequest, Step } from '@/types'

export const useSessionStore = defineStore('session', {
  state: () => ({
    suggestion: null as Suggestion | null,
    chosenIndex: 0 as number, // 0=primary, 1..n=备选
    steps: [] as Step[],
    stepsAction: '' as string,
    asking: false,
    stepsLoading: false,
    completing: false,
    todayCount: 0,
    tick: 0, // 完成数跳变动画触发器
    history: [] as { user_input: string; action: string }[], // 多轮对话历史
  }),
  getters: {
    chosen: (s): Suggestion['primary'] | null => {
      if (!s.suggestion) return null
      return s.chosenIndex === 0
        ? s.suggestion.primary
        : s.suggestion.alternatives[s.chosenIndex - 1] ?? null
    },
  },
  actions: {
    async ask(req: SuggestionRequest) {
      this.asking = true
      this.steps = []
      this.stepsAction = ''
      try {
        this.suggestion = await api.createSuggestion(req)
        this.chosenIndex = 0
        this.history = []
      } finally {
        this.asking = false
      }
    },
    /** 追问：沿用当前会话的历史上下文，AI 基于上文重新给建议 */
    async followup(text: string) {
      const s = this.suggestion
      if (!s || !text.trim()) return
      this.asking = true
      try {
        const prev = this.chosen?.action ?? ''
        const res = await api.createSuggestion({ user_input: text }, s.session_id)
        this.history.push({ user_input: text, action: prev })
        this.suggestion = res
        this.chosenIndex = 0
        this.steps = []
        this.stepsAction = ''
      } finally {
        this.asking = false
      }
    },
    /** 记录选择（也用于“换个建议”反馈） */
    async choose(action?: string, feedback?: string) {
      if (!this.suggestion) return
      await api.choose(this.suggestion.session_id, action, feedback)
    },
    switchTo(index: number) {
      this.chosenIndex = index
      this.steps = []
      this.stepsAction = ''
    },
    async loadSteps() {
      const s = this.suggestion
      const item = this.chosen
      if (!s || !item) return
      if (this.stepsAction === item.action && this.steps.length) return
      this.stepsLoading = true
      try {
        this.steps = (await api.createSteps(s.session_id, item.action)).steps
        this.stepsAction = item.action
      } finally {
        this.stepsLoading = false
      }
    },
    async regenerateSteps() {
      const s = this.suggestion
      const item = this.chosen
      if (!s || !item) return
      this.stepsLoading = true
      try {
        this.steps = (await api.createSteps(s.session_id, item.action, true)).steps
        this.stepsAction = item.action
      } finally {
        this.stepsLoading = false
      }
    },
    async completeStep(stepId: number) {
      await api.completeStep(stepId)
      const st = this.steps.find(s => s.id === stepId)
      if (st) st.status = 'done'
    },
    /** 完成打卡：今日完成数 +1 */
    async completeAction() {
      const s = this.suggestion
      const item = this.chosen
      if (!s || !item || this.completing) return
      this.completing = true
      try {
        await api.createCompletion(s.session_id, item.action, item.category, item.source_todo_id)
        this.todayCount += 1
        this.tick += 1
        this.suggestion = null
        this.steps = []
        this.stepsAction = ''
        this.chosenIndex = 0
        this.history = []
      } finally {
        this.completing = false
      }
    },
    dismiss() {
      this.suggestion = null
      this.steps = []
      this.stepsAction = ''
      this.history = []
    },
  },
})
