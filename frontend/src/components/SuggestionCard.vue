<script setup lang="ts">
import { Plus, RefreshCw, X, ListChecks, Zap, CornerDownLeft } from 'lucide-vue-next'
import { ref } from 'vue'
import type { SuggestionItem } from '@/types'

defineProps<{
  item: SuggestionItem
  isPrimary: boolean
  notRecommend?: string | null
}>()

const emit = defineEmits<{
  (e: 'do'): void
  (e: 'steps'): void
  (e: 'retry'): void
  (e: 'skip'): void
  (e: 'followup', text: string): void
}>()

const followupText = ref('')

function sendFollowup() {
  const t = followupText.value.trim()
  if (!t) return
  emit('followup', t)
  followupText.value = ''
}

const lightClass = (p: string) =>
  p === '高' ? 'sd-light--high' : p === '中' ? 'sd-light--mid' : 'sd-light--low'
</script>

<template>
  <div
    class="sd-sug"
    :class="{ 'sd-sug--alt': !isPrimary }"
  >
    <div
      class="sd-trigger-line"
      :class="{ 'sd-trigger-line--alt': !isPrimary }"
    />

    <!-- 元信息行 -->
    <div class="sd-sug__meta">
      <span class="sd-tag">{{ item.category }}</span>
      <span class="sd-sug__priority">
        <span class="sd-light" :class="lightClass(item.priority)" />
        <span class="sd-mono sd-xs">{{ item.priority }}优先</span>
      </span>
      <span class="sd-sug__time sd-mono sd-xs">约 {{ item.estimated_minutes }} 分钟</span>
      <span v-if="isPrimary" class="sd-sug__primary sd-xs">主建议</span>
    </div>

    <!-- 行动 -->
    <h2 class="sd-sug__action sd-title">{{ item.action }}</h2>

    <!-- 时间段规划 -->
    <div v-if="item.time_slots?.length" class="sd-sug__slots">
      <p class="sd-sug__slots-title sd-xs sd-dim sd-mono">时间段规划</p>
      <div v-for="(s, i) in item.time_slots" :key="i" class="sd-sug__slot">
        <span class="sd-sug__slot-time sd-mono sd-xs">{{ s.start }} – {{ s.end }}</span>
        <span class="sd-sug__slot-action sd-xs">{{ s.action }}</span>
        <span class="sd-sug__slot-min sd-mono sd-xs sd-dim">{{ s.minutes }}′</span>
      </div>
    </div>

    <!-- 为什么 -->
    <div class="sd-sug__reason">
      <p><span class="sd-reason-label">为什么</span>{{ item.reason }}</p>
      <p><span class="sd-reason-label">为什么现在</span>{{ item.fit_reason }}</p>
    </div>

    <!-- 不建议 -->
    <p v-if="notRecommend" class="sd-sug__not sd-alert-c sd-xs">
      ⛔ 不建议：{{ notRecommend }}
    </p>

    <!-- 决策按钮 -->
    <button class="sd-trigger sd-sug__do" @click="emit('do')">
      <Zap :size="18" :stroke-width="2.4" />
      就做这个
    </button>
    <div class="sd-sug__ghosts">
      <button class="sd-ghost" @click="emit('steps')">
        <ListChecks :size="15" /> 帮我拆步骤
      </button>
      <button class="sd-ghost" @click="emit('retry')">
        <RefreshCw :size="15" /> 换个建议
      </button>
      <button class="sd-ghost" @click="emit('skip')">
        <X :size="15" /> 先不做
      </button>
    </div>
    <div class="sd-sug__tip sd-xs sd-dim">
      <Plus :size="12" /> 零惩罚：跳过、放弃都不会被记录
    </div>

    <!-- 追问：做过了 / 换个方向 的二次沟通 -->
    <div class="sd-sug__followup">
      <input
        v-model="followupText"
        placeholder="这事做过了，换个建议…"
        maxlength="120"
        @keyup.enter="sendFollowup"
      />
      <button class="sd-ghost" :disabled="!followupText.trim()" @click="sendFollowup">
        <CornerDownLeft :size="15" /> 追问
      </button>
    </div>
  </div>
</template>

<style scoped>
.sd-sug {
  position: relative;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-radius: var(--sd-radius);
  box-shadow: var(--sd-shadow);
  padding: 16px 16px 14px;
  margin-bottom: 14px;
}

.sd-sug--alt {
  opacity: 0.92;
}

.sd-sug__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}

.sd-sug__priority {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.sd-sug__time {
  color: var(--sd-text-dim);
}

.sd-sug__primary {
  margin-left: auto;
  color: var(--sd-action);
  border: 1px solid var(--sd-action);
  border-radius: 2px;
  padding: 0 6px;
  font-family: var(--sd-font-mono);
}

.sd-sug__action {
  font-size: 20px;
  line-height: 1.45;
  margin-bottom: 10px;
}

.sd-sug__slots {
  margin-bottom: 10px;
  border: 1px dashed var(--sd-border);
  border-radius: 3px;
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sd-sug__slots-title {
  margin-bottom: 2px;
}

.sd-sug__slot {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.sd-sug__slot-time {
  flex: none;
  color: var(--sd-action);
  min-width: 86px;
}

.sd-sug__slot-action {
  flex: 1;
  color: var(--sd-text-dim);
  line-height: 1.5;
}

.sd-sug__slot-min {
  flex: none;
}

.sd-sug__reason {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 12px;
  background: var(--sd-bg);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  margin-bottom: 10px;
}

.sd-sug__reason p {
  font-size: 13px;
  color: var(--sd-text-dim);
  line-height: 1.6;
}

.sd-reason-label {
  display: inline-block;
  color: var(--sd-text);
  font-size: 12px;
  font-family: var(--sd-font-mono);
  margin-right: 8px;
}

.sd-sug__not {
  margin-bottom: 10px;
}

.sd-sug__do {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.sd-sug__ghosts {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 8px;
  margin-top: 8px;
}

.sd-sug__ghosts .sd-ghost {
  width: 100%;
  height: 34px;
  padding: 0 4px;
  font-size: 12px;
}

.sd-sug__tip {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  margin-top: 10px;
  color: var(--sd-text-dim);
}

.sd-sug__followup {
  display: flex;
  gap: 8px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--sd-border);
}

.sd-sug__followup input {
  flex: 1;
  height: 34px;
  padding: 0 12px;
  background: var(--sd-bg);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  color: var(--sd-text);
  font-size: 12px;
  outline: none;
}

.sd-sug__followup input::placeholder {
  color: var(--sd-text-faint, var(--sd-text-dim));
}

.sd-sug__followup .sd-ghost {
  height: 34px;
  padding: 0 12px;
  flex: none;
}
</style>
