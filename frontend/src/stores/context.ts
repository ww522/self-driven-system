/** 上下文 store：L1/L2 与 Onboarding 状态（对应信息分层设计）。 */
import { defineStore } from 'pinia'
import { api } from '@/api'
import type { Profile, ProfileInput, Stage, StageInput } from '@/types'

export const useContextStore = defineStore('context', {
  state: () => ({
    checked: false, // 是否已完成初始化检查
    onboardingDone: false,
    profile: null as Profile | null,
    stage: null as Stage | null,
    saving: false,
  }),
  actions: {
    /** 启动时检查是否已完成 Onboarding（任一缺失即未完成） */
    async init() {
      if (this.checked) return
      try {
        this.profile = await api.getProfile()
      } catch {
        this.profile = null
      }
      try {
        this.stage = await api.getStage()
      } catch {
        this.stage = null
      }
      this.onboardingDone = !!(this.profile && this.stage)
      this.checked = true
    },
    async saveProfile(data: ProfileInput) {
      this.saving = true
      try {
        this.profile = await api.saveProfile(data)
      } finally {
        this.saving = false
      }
      await this.refreshOnboarding()
    },
    async saveStage(data: StageInput) {
      this.saving = true
      try {
        this.stage = await api.saveStage(data)
      } finally {
        this.saving = false
      }
      await this.refreshOnboarding()
    },
    async refreshOnboarding() {
      this.onboardingDone = !!(this.profile && this.stage)
    },
  },
})
