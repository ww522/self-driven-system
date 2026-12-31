<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, ArrowRight, Plus, Check } from 'lucide-vue-next'
import { showToast } from 'vant'
import 'vant/lib/toast/style'
import { useContextStore } from '@/stores/context'

const router = useRouter()
const context = useContextStore()

const step = ref(1)
const saving = ref(false)

// ---------- L1 数据 ----------
const l1 = reactive({
  personality: [] as string[],
  education: '',
  skills: [] as string[],
  routine: '',
  interests: [] as string[],
  living_context: '',
  health_note: '',
  extra_note: '',
})
// 自定义标签输入
const skillInput = ref('')
const interestInput = ref('')
const personalityOther = ref('')

const personalityOptions = ['内向', '外向', '宅', '自律差', '完美主义', '行动派', '敏感', '拖延']
// 通过“添加”录入的自定义性格（不在预设选项里），用于界面展示
const customPersonality = computed(() => l1.personality.filter(v => !personalityOptions.includes(v)))
const skillPresets = ['前端', '后端', '全栈', 'DevOps', '算法']
const interestPresets = ['游戏', '运动', '阅读', '创作', '音乐', '电影', '健身', '做饭']

// ---------- L2 数据 ----------
const l2 = reactive({
  stage_type: '',
  stage_description: '',
  directions: [] as string[],
  challenges: '',
  weekly_goal: '',
  extra_note: '',
})
const directionInput = ref('')
const stageOptions = ['迷茫期', '奋斗期', '转型期', '平稳期', '低谷期']

const totalSteps = 9 // 1~9 屏
const progress = computed(() => Math.round((step.value / totalSteps) * 100))

function toggle(list: string[], v: string) {
  const i = list.indexOf(v)
  if (i >= 0) list.splice(i, 1)
  else list.push(v)
}

function addCustom(list: string[], input: { value: string }) {
  const v = input.value.trim()
  if (!v) return
  if (list.includes(v)) {
    showToast('已添加过')
    return
  }
  list.push(v)
  // 注意：添加成功后不清空输入框，方便继续输入/核对
}

function addDirection() {
  const v = directionInput.value.trim()
  if (!v) return
  if (l2.directions.length >= 3) {
    showToast('最多 3 个方向')
    return
  }
  if (l2.directions.includes(v)) return
  l2.directions.push(v)
  directionInput.value = ''
}

const canNext = computed(() => {
  switch (step.value) {
    case 1: return l1.personality.length > 0
    case 2: return l1.education.trim().length > 0
    case 4: return l1.living_context.trim().length > 0
    case 6: return l2.stage_type.length > 0
    case 7: return l2.directions.length > 0
    default: return true
  }
})

function exit() {
  router.replace('/settings')
}

async function next() {
  if (!canNext.value) {
    showToast('请先完成本页必填项')
    return
  }
  // 每屏结束时，把“其他”输入合并进对应数组（去重，因为输入框不再清空）
  if (step.value === 1 && personalityOther.value.trim() && !l1.personality.includes(personalityOther.value.trim())) {
    l1.personality.push(personalityOther.value.trim())
  }
  if (step.value === 5) {
    saving.value = true
    try {
      await context.saveProfile({ ...l1 })
    } finally {
      saving.value = false
    }
  }
  if (step.value === 8) {
    saving.value = true
    try {
      await context.saveStage({ ...l2 })
      showToast('信息已保存')
      exit()
    } finally {
      saving.value = false
    }
    return
  }
  step.value += 1
  window.scrollTo(0, 0)
}

function back() {
  if (step.value === 1) {
    exit()
    return
  }
  step.value -= 1
  window.scrollTo(0, 0)
}
</script>

<template>
  <div class="ob">
    <!-- 顶部：返回 + 进度 -->
    <div class="ob__top">
      <button class="sd-ghost" style="padding: 0 10px; height: 32px" @click="exit">
        <ArrowLeft :size="15" /> 返回
      </button>
      <span class="sd-mono sd-xs sd-dim">STEP {{ String(step).padStart(2, '0') }} / {{ String(totalSteps).padStart(2, '0') }}</span>
      <div class="ob__bar">
        <div class="ob__fill" :style="{ width: progress + '%' }" />
      </div>
    </div>

    <template v-if="step === 1">
      <h1 class="ob__q sd-title">你的性格特点？</h1>
      <p class="ob__hint sd-xs sd-dim">多选，可补充</p>
      <div class="ob__chips">
        <button
          v-for="v in personalityOptions"
          :key="v"
          class="ob__chip"
          :class="{ 'ob__chip--on': l1.personality.includes(v) }"
          @click="toggle(l1.personality, v)"
        >{{ v }}</button>
      </div>
      <div class="ob__custom">
        <input v-model="personalityOther" placeholder="其他性格（可选）" maxlength="20" />
        <button class="sd-ghost" @click="addCustom(l1.personality, { value: personalityOther })"><Plus :size="14" /> 添加</button>
      </div>
      <div v-if="customPersonality.length" class="ob__added">
        <span v-for="s in customPersonality" :key="s" class="sd-tag">{{ s }}</span>
      </div>
    </template>

    <template v-else-if="step === 2">
      <h1 class="ob__q sd-title">学历与技能栈？</h1>
      <p class="ob__hint sd-xs sd-dim">学历专业 + 常用技术</p>
      <input v-model="l1.education" class="ob__text" placeholder="如：计算机本科" maxlength="40" />
      <div class="ob__chips">
        <button
          v-for="v in skillPresets"
          :key="v"
          class="ob__chip"
          :class="{ 'ob__chip--on': l1.skills.includes(v) }"
          @click="toggle(l1.skills, v)"
        >{{ v }}</button>
      </div>
      <div class="ob__custom">
        <input v-model="skillInput" placeholder="具体技术，如 Vue / Python" maxlength="20" />
        <button class="sd-ghost" @click="addCustom(l1.skills, { value: skillInput })"><Plus :size="14" /> 添加</button>
      </div>
      <div v-if="l1.skills.length" class="ob__added">
        <span v-for="s in l1.skills" :key="s" class="sd-tag">{{ s }}</span>
      </div>
    </template>

    <template v-else-if="step === 3">
      <h1 class="ob__q sd-title">作息与兴趣？</h1>
      <input v-model="l1.routine" class="ob__text" placeholder="如：晚睡晚起，2 点睡 10 点起" maxlength="40" />
      <div class="ob__chips">
        <button
          v-for="v in interestPresets"
          :key="v"
          class="ob__chip"
          :class="{ 'ob__chip--on': l1.interests.includes(v) }"
          @click="toggle(l1.interests, v)"
        >{{ v }}</button>
      </div>
      <div class="ob__custom">
        <input v-model="interestInput" placeholder="其他兴趣（可选）" maxlength="20" />
        <button class="sd-ghost" @click="addCustom(l1.interests, { value: interestInput })"><Plus :size="14" /> 添加</button>
      </div>
    </template>

    <template v-else-if="step === 4">
      <h1 class="ob__q sd-title">生活环境与健康？</h1>
      <div class="ob__chips">
        <button
          v-for="v in ['独居', '合租']"
          :key="v"
          class="ob__chip"
          :class="{ 'ob__chip--on': l1.living_context.includes(v) }"
          @click="l1.living_context = v"
        >{{ v }}</button>
      </div>
      <input v-model="l1.health_note" class="ob__text" placeholder="健康备注，如：久坐、睡眠一般（可选）" maxlength="60" />
    </template>

    <template v-else-if="step === 5">
      <h1 class="ob__q sd-title">L1 补充信息</h1>
      <p class="ob__hint sd-xs sd-dim">上面没覆盖的、想让我知道的，写在这里（可选）</p>
      <textarea v-model="l1.extra_note" class="ob__area" placeholder="如：最近在学 Rust；周末一般一个人待着…" maxlength="300" />
    </template>

    <template v-else-if="step === 6">
      <h1 class="ob__q sd-title">你目前处于什么阶段？</h1>
      <div class="ob__chips">
        <button
          v-for="v in stageOptions"
          :key="v"
          class="ob__chip"
          :class="{ 'ob__chip--on': l2.stage_type === v }"
          @click="l2.stage_type = v"
        >{{ v }}</button>
      </div>
      <input v-model="l2.stage_description" class="ob__text" placeholder="一句话描述现状（可选）" maxlength="60" />
    </template>

    <template v-else-if="step === 7">
      <h1 class="ob__q sd-title">想推进的方向？</h1>
      <p class="ob__hint sd-xs sd-dim">1~3 条，如「提升后端能力」</p>
      <div class="ob__custom">
        <input v-model="directionInput" placeholder="输入一个方向" maxlength="30" />
        <button class="sd-ghost" @click="addDirection"><Plus :size="14" /> 添加</button>
      </div>
      <div v-if="l2.directions.length" class="ob__added">
        <span v-for="(d, i) in l2.directions" :key="d" class="sd-tag">
          {{ i + 1 }}. {{ d }}
        </span>
      </div>
    </template>

    <template v-else-if="step === 8">
      <h1 class="ob__q sd-title">挑战与本周目标</h1>
      <input v-model="l2.challenges" class="ob__text" placeholder="近期挑战/烦恼，如：工作没成就感（可选）" maxlength="60" />
      <input v-model="l2.weekly_goal" class="ob__text" placeholder="本周小目标（可选）" maxlength="40" />
      <textarea v-model="l2.extra_note" class="ob__area" placeholder="L2 补充信息（可选）" maxlength="300" />
    </template>

    <!-- 底部操作 -->
    <div class="ob__nav">
      <button class="sd-ghost" @click="back">{{ step === 1 ? '取消' : '上一步' }}</button>
      <button
        class="sd-trigger"
        style="flex: 1"
        :disabled="saving || !canNext"
        @click="next"
      >
        <template v-if="saving"><span class="sd-blink">保存中…</span></template>
        <template v-else>
          {{ step === 5 ? '完成基本盘，下一步' : step === 8 ? '完成，保存' : '下一步' }}
          <Check v-if="step === 8" :size="18" />
          <ArrowRight v-else :size="18" />
        </template>
      </button>
    </div>
  </div>
</template>

<style scoped>
.ob {
  padding: 20px 0 90px;
}

.ob__top {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.ob__bar {
  flex: 1;
  height: 4px;
  background: var(--sd-border);
  border-radius: 2px;
  overflow: hidden;
}

.ob__fill {
  height: 100%;
  background: var(--sd-action);
  transition: width 0.3s ease;
}

.ob__q {
  font-size: 22px;
  margin-bottom: 6px;
}

.ob__hint {
  margin-bottom: 16px;
}

.ob__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}

.ob__chip {
  padding: 8px 16px;
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  background: var(--sd-panel);
  color: var(--sd-text-dim);
  font-size: 14px;
  cursor: pointer;
  transition: all 0.15s;
}

.ob__chip--on {
  background: var(--sd-panel-hi);
  border-color: var(--sd-action);
  color: var(--sd-action);
  box-shadow: inset 0 0 0 1px var(--sd-action);
}

.ob__text,
.ob__area {
  width: 100%;
  padding: 12px 14px;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  color: var(--sd-text);
  font-size: 14px;
  outline: none;
  margin-bottom: 14px;
  font-family: var(--sd-font-body);
}

.ob__text:focus,
.ob__area:focus {
  border-color: var(--sd-action);
}

.ob__area {
  min-height: 96px;
  resize: vertical;
}

.ob__custom {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.ob__custom input {
  flex: 1;
  height: 36px;
  padding: 0 12px;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  color: var(--sd-text);
  font-size: 13px;
  outline: none;
}

.ob__added {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.ob__nav {
  position: fixed;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 100%;
  max-width: 480px;
  display: flex;
  gap: 10px;
  padding: 12px 16px calc(12px + env(safe-area-inset-bottom));
  background: rgba(11, 14, 20, 0.96);
  border-top: 1px solid var(--sd-border);
  z-index: 20;
}
</style>
