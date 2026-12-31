<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Save, Cpu, UserRound, PencilLine, History } from 'lucide-vue-next'
import { showToast } from 'vant'
import 'vant/lib/toast/style'
import { api } from '@/api'
import { useContextStore } from '@/stores/context'
import type { ProfileInput, StageInput } from '@/types'
import { http } from '@/api'
import { finishLogout } from '@/auth'

const router = useRouter()
const context = useContextStore()
const signingOut = ref(false)
async function logout() {
  signingOut.value = true
  try {
    await http.post('/auth/logout')
    finishLogout()
  } finally { signingOut.value = false }
}

const ai = ref<{ ai_configured: boolean; model: string }>({ ai_configured: false, model: '' })

const l1 = reactive<ProfileInput>({
  personality: [],
  education: '',
  skills: [],
  routine: '',
  interests: [],
  living_context: '',
  health_note: '',
  extra_note: '',
})
const l2 = reactive<StageInput>({
  stage_type: '',
  stage_description: '',
  directions: [],
  challenges: '',
  weekly_goal: '',
  extra_note: '',
})

const l1Changed = ref(false)
const l2Changed = ref(false)

const profileFilled = computed(() => !!(context.profile && context.profile.personality.length))
const stageFilled = computed(() => !!(context.stage && context.stage.directions.length))
const needOnboarding = computed(() => !profileFilled.value || !stageFilled.value)

onMounted(async () => {
  await context.init()
  try {
    const h = await api.health()
    ai.value = h
  } catch {
    ai.value = { ai_configured: false, model: '—' }
  }
  if (context.profile) Object.assign(l1, context.profile)
  if (context.stage) Object.assign(l2, context.stage)
})

function join(v: string[] | string): string {
  return Array.isArray(v) ? v.join('，') : String(v || '')
}
function splitInto(v: string): string[] {
  return v.split(/[，,、\n]/).map(s => s.trim()).filter(Boolean)
}

async function saveL1() {
  const data: ProfileInput = {
    ...l1,
    personality: splitInto(join(l1.personality)),
    skills: splitInto(join(l1.skills)),
    interests: splitInto(join(l1.interests)),
  }
  await context.saveProfile(data)
  showToast('L1 已保存')
  l1Changed.value = false
}

async function saveL2() {
  await context.saveStage({ ...l2, directions: splitInto(join(l2.directions)) })
  showToast('L2 已保存')
  l2Changed.value = false
}
</script>

<template>
  <div>
    <h1 class="st__title sd-title">设置</h1>
    <div class="sd-panel">
      <div class="st__head"><span>私人空间</span><span class="sd-xs sd-dim">登录保持 30 天</span></div>
      <button class="sd-ghost" :disabled="signingOut" @click="logout">{{ signingOut ? '正在退出…' : '退出登录' }}</button>
    </div>

    <!-- AI 状态 -->
    <div class="sd-panel sd-boot">
      <div class="st__ai">
        <Cpu :size="18" :class="ai.ai_configured ? 'sd-action-c' : 'sd-dim'" />
        <div>
          <p class="sd-sm">
            AI 服务
            <span v-if="ai.ai_configured" class="sd-done-c">● 已配置</span>
            <span v-else class="sd-alert-c">● 未配置</span>
          </p>
          <p class="sd-xs sd-dim sd-mono">{{ ai.model }} · 未配置时自动用待办池兜底</p>
          <p class="sd-xs sd-dim" style="margin-top: 4px; line-height: 1.6">
            注意：你的个人信息和提问会发送给 DeepSeek 云端处理，本地会留存完整提示词日志。
          </p>
        </div>
      </div>
    </div>

    <!-- AI 追溯日志入口 -->
    <div class="sd-panel sd-boot" style="animation-delay: 0.02s">
      <div class="st__head">
        <span class="sd-title sd-sm"><History :size="14" style="vertical-align: -2px" /> AI 追溯日志</span>
        <span class="sd-xs sd-dim">完整流程留痕</span>
      </div>
      <p class="sd-xs sd-dim st__need">
        每次提问 AI 的完整记录：我的提问 → 最终提示词 → AI 回答，可回溯调优。
      </p>
      <button class="sd-ghost" style="width: 100%" @click="router.push('/logs')">
        <History :size="15" /> 查看日志
      </button>
    </div>

    <!-- 个人信息录入入口（子模块） -->
    <div class="sd-panel sd-boot" style="animation-delay: 0.03s">
      <div class="st__head">
        <span class="sd-title sd-sm"><UserRound :size="14" style="vertical-align: -2px" /> 个人信息</span>
        <span class="sd-xs sd-dim">L1 基本盘 + L2 当前阶段</span>
      </div>
      <p v-if="needOnboarding" class="sd-sm sd-dim st__need">
        还没录入个人信息，建议先录一次——AI 建议会基于它生成，更贴合你。
      </p>
      <div class="st__filled">
        <span class="sd-xs" :class="profileFilled ? 'sd-done-c' : 'sd-alert-c'">
          {{ profileFilled ? '● L1 已录入' : '○ L1 未录入' }}
        </span>
        <span class="sd-xs" :class="stageFilled ? 'sd-done-c' : 'sd-alert-c'">
          {{ stageFilled ? '● L2 已录入' : '○ L2 未录入' }}
        </span>
      </div>
      <button
        v-if="needOnboarding"
        class="sd-trigger"
        style="margin-top: 12px"
        @click="router.push('/onboarding')"
      >
        录入个人信息
      </button>
      <button
        v-else
        class="sd-ghost"
        style="margin-top: 12px; width: 100%"
        @click="router.push('/onboarding')"
      >
        <PencilLine :size="15" /> 重新录入
      </button>
    </div>

    <!-- L1 编辑 -->
    <div class="sd-panel sd-boot" style="animation-delay: 0.05s">
      <div class="st__head">
        <span class="sd-title sd-sm">L1 · 个人基本情况</span>
        <span class="sd-xs sd-dim">长期稳定，影响所有建议</span>
      </div>
      <div class="st__field">
        <label>性格特点</label>
        <input v-model="l1.personality" placeholder="如：内向，宅，完美主义" @input="l1Changed = true" />
      </div>
      <div class="st__field">
        <label>学历与专业</label>
        <input v-model="l1.education" placeholder="如：计算机本科" @input="l1Changed = true" />
      </div>
      <div class="st__field">
        <label>技能栈</label>
        <input v-model="l1.skills" placeholder="如：前端，Vue，Python" @input="l1Changed = true" />
      </div>
      <div class="st__field">
        <label>作息习惯</label>
        <input v-model="l1.routine" placeholder="如：晚睡晚起" @input="l1Changed = true" />
      </div>
      <div class="st__field">
        <label>兴趣</label>
        <input v-model="l1.interests" placeholder="如：游戏，运动，阅读" @input="l1Changed = true" />
      </div>
      <div class="st__field">
        <label>生活环境</label>
        <input v-model="l1.living_context" placeholder="如：独居，无宠物" @input="l1Changed = true" />
      </div>
      <div class="st__field">
        <label>健康状况</label>
        <input v-model="l1.health_note" placeholder="如：久坐，睡眠一般" @input="l1Changed = true" />
      </div>
      <div class="st__field">
        <label>补充信息</label>
        <textarea v-model="l1.extra_note" placeholder="其他想让我知道的" rows="2" @input="l1Changed = true" />
      </div>
      <button class="sd-trigger" :disabled="!l1Changed" @click="saveL1">
        <Save :size="16" /> 保存 L1
      </button>
    </div>

    <!-- L2 编辑 -->
    <div class="sd-panel sd-boot" style="animation-delay: 0.1s">
      <div class="st__head">
        <span class="sd-title sd-sm">L2 · 当前阶段</span>
        <span class="sd-xs sd-dim">中短期，建议每 1~2 周回顾更新</span>
      </div>
      <div class="st__field">
        <label>当前阶段</label>
        <input v-model="l2.stage_type" placeholder="如：迷茫期 / 奋斗期" @input="l2Changed = true" />
      </div>
      <div class="st__field">
        <label>阶段描述</label>
        <input v-model="l2.stage_description" placeholder="一句话描述现状" @input="l2Changed = true" />
      </div>
      <div class="st__field">
        <label>想推进的方向（用逗号分隔，1~3 条）</label>
        <input v-model="l2.directions" placeholder="如：提升后端能力，做开源项目" @input="l2Changed = true" />
      </div>
      <div class="st__field">
        <label>近期挑战/烦恼</label>
        <input v-model="l2.challenges" placeholder="如：睡眠不好" @input="l2Changed = true" />
      </div>
      <div class="st__field">
        <label>本周小目标</label>
        <input v-model="l2.weekly_goal" placeholder="可选" @input="l2Changed = true" />
      </div>
      <div class="st__field">
        <label>补充信息</label>
        <textarea v-model="l2.extra_note" placeholder="其他想让我知道的" rows="2" @input="l2Changed = true" />
      </div>
      <button class="sd-trigger" :disabled="!l2Changed" @click="saveL2">
        <Save :size="16" /> 保存 L2
      </button>
    </div>
  </div>
</template>

<style scoped>
.st__title {
  font-size: 24px;
  margin-bottom: 14px;
}

.st__ai {
  display: flex;
  align-items: center;
  gap: 12px;
}

.st__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 12px;
}

.st__need {
  margin-bottom: 8px;
}

.st__filled {
  display: flex;
  gap: 16px;
  margin-top: 2px;
}

.st__field {
  margin-bottom: 10px;
}

.st__field label {
  display: block;
  font-size: 12px;
  color: var(--sd-text-dim);
  margin-bottom: 4px;
}

.st__field input,
.st__field textarea {
  width: 100%;
  padding: 10px 12px;
  background: var(--sd-bg);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  color: var(--sd-text);
  font-size: 13px;
  outline: none;
  font-family: var(--sd-font-body);
  resize: vertical;
}

.st__field input:focus,
.st__field textarea:focus {
  border-color: var(--sd-action);
}

.st__field textarea {
  min-height: 48px;
}
</style>
