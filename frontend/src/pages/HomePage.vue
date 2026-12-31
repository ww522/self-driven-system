<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { Zap, Inbox } from 'lucide-vue-next'
import { showToast } from 'vant'
import 'vant/lib/toast/style'
import { api } from '@/api'
import HudBar from '@/components/HudBar.vue'
import StateSelector from '@/components/StateSelector.vue'
import SuggestionCard from '@/components/SuggestionCard.vue'
import StepsPanel from '@/components/StepsPanel.vue'
import { useSessionStore } from '@/stores/session'
import type { Summary } from '@/types'

const session = useSessionStore()
const input = ref('')
const state = reactive<{ energy?: '高' | '中' | '低'; time?: string; mood?: string }>({})
const summary = ref<Summary | null>(null)
const showRecent = ref(false)
const showHistory = ref(false)
const quickTodo = ref('')
const addingTodo = ref(false)

onMounted(async () => {
  refreshSummary()
})

async function refreshSummary() {
  try {
    summary.value = await api.getSummary()
    session.todayCount = summary.value.today_count
  } catch {
    /* 后端未启动时静默 */
  }
}

function onStateChange(v: { energy?: '高' | '中' | '低'; time?: string; mood?: string }) {
  Object.assign(state, v)
}

async function ask() {
  const text = input.value.trim()
  if (!text && !state.energy && !state.time) {
    showToast('说点什么，或选一下此刻状态')
    return
  }
  await session.ask({
    user_input: text || undefined,
    energy_level: state.energy,
    available_time: state.time as '30分钟内' | '1-2小时' | '半天' | undefined,
    mood: state.mood,
  })
  if (text) input.value = ''
}

async function doAction() {
  const item = session.chosen
  if (!item) return
  await session.choose(item.action)
  await session.completeAction()
  showToast('干得漂亮，今天又完成一件 ✓')
  refreshSummary()
}

async function retry() {
  if (!session.suggestion) return
  await session.choose(undefined, '换个建议')
  await session.ask({
    user_input: input.value.trim() || undefined,
    energy_level: state.energy,
    available_time: state.time as '30分钟内' | '1-2小时' | '半天' | undefined,
    mood: state.mood,
  })
}

async function addQuickTodo() {
  const title = quickTodo.value.trim()
  if (!title) return
  addingTodo.value = true
  try {
    await api.createTodo({ title, category: '其他', priority: '中' })
    quickTodo.value = ''
    showToast('已随手记入待办池')
    refreshSummary()
  } finally {
    addingTodo.value = false
  }
}

function formatDay(d: string) {
  const today = new Date().toISOString().slice(0, 10)
  if (d === today) return '今天'
  return `${d.slice(5).replace('-', '/')}`
}
</script>

<template>
  <div>
    <HudBar
      :today-count="session.todayCount"
      :high-open="summary?.high_priority_open ?? 0"
      :tick="session.tick"
    />

    <!-- 决策面板 -->
    <div class="sd-panel sd-boot" style="animation-delay: 0.05s">
      <div class="hp__panel-title">
        <span class="sd-title sd-sm">此刻状态</span>
        <span class="sd-xs sd-dim">选填，也可直接提问</span>
      </div>
      <StateSelector @change="onStateChange" />

      <div id="question" class="sd-ask" style="margin-top: 12px">
        <input
          id="today-question"
          v-model="input"
          placeholder="不知道该做什么，问一下…"
          maxlength="120"
          @keyup.enter="ask"
        />
        <button class="sd-ask__go" :disabled="session.asking" @click="ask">
          <Zap :size="20" :stroke-width="2.4" />
        </button>
      </div>
      <p v-if="session.asking" class="hp__loading sd-xs sd-dim sd-blink" style="margin-top: 8px">
        ▍点火中，正在从你的待办/方向里挑选最该做的那件事…
      </p>
    </div>

    <!-- 建议卡片 -->
    <template v-if="session.suggestion && session.chosen">
      <!-- 此前对话（多轮追问历史） -->
      <div v-if="session.history.length" class="hp__history sd-boot">
        <button class="hp__history-toggle" @click="showHistory = !showHistory">
          <span class="sd-sm sd-dim">此前对话 · {{ session.history.length }} 轮</span>
          <span class="sd-mono sd-xs sd-action-c">{{ showHistory ? '收起' : '展开' }}</span>
        </button>
        <div v-if="showHistory" class="hp__history-body">
          <div v-for="(h, i) in session.history" :key="i" class="hp__history-turn">
            <p class="hp__history-q sd-xs">
              <span class="sd-mono sd-dim">我</span>
              {{ h.user_input }}
            </p>
            <p class="hp__history-a sd-xs">
              <span class="sd-mono sd-dim">AI 当时</span>
              {{ h.action }}
            </p>
          </div>
        </div>
      </div>

      <SuggestionCard
        :key="session.chosen.action"
        class="sd-boot"
        :item="session.chosen"
        :is-primary="session.chosenIndex === 0"
        :not-recommend="session.suggestion.not_recommend"
        @do="doAction"
        @steps="session.loadSteps"
        @retry="retry"
        @skip="session.dismiss"
        @followup="session.followup"
      />

      <!-- 备选 -->
      <div v-if="session.suggestion.alternatives.length" class="hp__alts">
        <p class="hp__alts-title sd-xs sd-dim sd-mono">备选方案 · 点击切换</p>
        <div
          v-for="(alt, i) in session.suggestion.alternatives"
          :key="alt.action"
          class="hp__alt"
          :class="{ 'hp__alt--on': session.chosenIndex === i + 1 }"
          @click="session.switchTo(i + 1)"
        >
          <span class="sd-tag">{{ alt.category }}</span>
          <span class="hp__alt-title">{{ alt.action }}</span>
          <span class="sd-mono sd-xs sd-dim">约{{ alt.estimated_minutes }}′</span>
        </div>
      </div>

      <!-- 步骤拆解 -->
      <StepsPanel
        v-if="session.steps.length || session.stepsLoading"
        :steps="session.steps"
        :loading="session.stepsLoading"
        @complete="session.completeStep"
      />
    </template>

    <!-- 空态提示 -->
    <div v-else class="hp__empty sd-boot" style="animation-delay: 0.1s">
      <div class="hp__empty-mark sd-title">READY</div>
      <p class="sd-sm sd-dim">选好状态或问一个问题，<br />系统会把最该做的那件事递到你面前。</p>
    </div>

    <!-- 随手记 + 最近完成 -->
    <div class="sd-panel sd-boot" style="animation-delay: 0.15s">
      <div class="hp__panel-title">
        <span class="sd-title sd-sm"><Inbox :size="14" style="vertical-align: -2px" /> 随手记</span>
        <span class="sd-xs sd-dim">想到什么先倒进来，AI 会从这里取材</span>
      </div>
      <div class="hp__quick">
        <input
          v-model="quickTodo"
          placeholder="如：换床单 / 缴话费 / 想学的技术…"
          maxlength="50"
          :disabled="addingTodo"
          @keyup.enter="addQuickTodo"
        />
        <button class="sd-ghost" :disabled="addingTodo" @click="addQuickTodo">记下</button>
      </div>

      <div class="hp__recent">
        <button class="hp__recent-toggle" @click="showRecent = !showRecent">
          <span class="sd-sm sd-dim">最近 7 天完成记录</span>
          <span class="sd-mono sd-xs sd-action-c">{{ summary?.today_count ?? 0 }} 件</span>
        </button>
        <div v-if="showRecent && summary" class="hp__days">
          <div v-for="d in summary.recent_days" :key="d.date" class="hp__day">
            <span class="sd-xs sd-dim">{{ formatDay(d.date) }}</span>
            <span class="sd-xs sd-mono" :class="d.count ? 'sd-done-c' : 'sd-dim'">
              {{ d.count }} 件
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.hp__panel-title {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 12px;
}

.hp__loading {
  text-align: center;
}

.hp__alts-title {
  margin-bottom: 8px;
}

.hp__alt {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  margin-bottom: 8px;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-left: 3px solid transparent;
  border-radius: 3px;
  cursor: pointer;
  transition: all 0.15s;
}

.hp__alt--on {
  border-left-color: var(--sd-action);
  background: var(--sd-panel-hi);
}

.hp__alt-title {
  flex: 1;
  font-size: 13px;
  color: var(--sd-text-dim);
}

.hp__alt--on .hp__alt-title {
  color: var(--sd-text);
}

.hp__history {
  margin-bottom: 14px;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-radius: var(--sd-radius);
  padding: 8px 12px;
}

.hp__history-toggle {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: none;
  border: none;
  cursor: pointer;
  padding: 2px 0;
}

.hp__history-body {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-top: 1px dashed var(--sd-border);
  padding-top: 8px;
}

.hp__history-q,
.hp__history-a {
  line-height: 1.5;
  color: var(--sd-text-dim);
}

.hp__history-q .sd-mono,
.hp__history-a .sd-mono {
  margin-right: 6px;
}

.hp__empty {
  text-align: center;
  padding: 36px 0;
  border: 1px dashed var(--sd-border);
  border-radius: var(--sd-radius);
}

.hp__empty-mark {
  font-size: 26px;
  letter-spacing: 0.3em;
  color: var(--sd-action);
  margin-bottom: 10px;
  opacity: 0.85;
}

.hp__quick {
  display: flex;
  gap: 8px;
}

.hp__quick input {
  flex: 1;
  height: 36px;
  padding: 0 12px;
  background: var(--sd-bg);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  color: var(--sd-text);
  font-size: 13px;
  outline: none;
}

.hp__recent-toggle {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: none;
  border: none;
  border-top: 1px solid var(--sd-border);
  margin-top: 12px;
  padding-top: 12px;
  cursor: pointer;
}

.hp__days {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.hp__day {
  display: flex;
  justify-content: space-between;
  padding: 4px 2px;
  border-bottom: 1px dashed var(--sd-border);
}
</style>
