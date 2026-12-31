<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, MessageCircle, Terminal, Bot, ListChecks, AlertTriangle } from 'lucide-vue-next'
import { api } from '@/api'
import type { AiCallDetail } from '@/types'

const route = useRoute()
const router = useRouter()
const detail = ref<AiCallDetail | null>(null)
const showRawPrompt = ref(false)

onMounted(async () => {
  const id = Number(route.params.id)
  try {
    detail.value = await api.getLogDetail(id)
  } catch {
    router.push('/logs')
  }
})

// 解析 AI 原始返回
function parseResp(raw: string) {
  if (!raw) return { kind: 'empty', data: null as any }
  try {
    const o = JSON.parse(raw)
    if (Array.isArray(o)) return { kind: 'steps', data: o }
    if (o && typeof o === 'object') {
      if (o.fallback) return { kind: 'fallback', data: o }
      if (o.primary) return { kind: 'suggestion', data: o }
    }
    return { kind: 'empty', data: null }
  } catch {
    return { kind: 'empty', data: null }
  }
}

// 解析结构化消息 [{role, content}]
function parseMessages(raw: string): { role: string; content: string }[] {
  if (!raw) return []
  try {
    const a = JSON.parse(raw)
    return Array.isArray(a) ? a : []
  } catch {
    return []
  }
}

const resp = computed(() => (detail.value ? parseResp(detail.value.response_raw) : { kind: 'empty', data: null }))
const messages = computed(() => (detail.value ? parseMessages(detail.value.messages_json) : []))
const roleLabel = (r: string) => (r === 'system' ? 'System（AI 人格 / 你的信息）' : 'Human（你的消息）')
</script>

<template>
  <div v-if="detail">
    <div class="ld__bar">
      <button class="ld__back" @click="router.push('/logs')">
        <ArrowLeft :size="18" />
      </button>
      <h1 class="sd-title ld__title">追溯详情 #{{ detail.id }}</h1>
    </div>

    <!-- 元信息 -->
    <div class="sd-panel">
      <div class="ld__meta">
        <span class="sd-xs sd-dim sd-mono">{{ detail.created_at }}</span>
        <span class="ld__tag" :class="detail.call_type === 'steps' ? 'ld__tag--alt' : ''">
          {{ detail.call_type === 'steps' ? '步骤拆解' : 'AI 建议' }}
        </span>
        <span class="ld__tag" :class="detail.fallback_reason ? 'ld__tag--warn' : 'ld__tag--ok'">
          {{ detail.fallback_reason ? '兜底' : '正常' }}
        </span>
      </div>
      <div class="sd-xs sd-dim sd-mono ld__meta2">
        <span>{{ detail.model }}</span>
        <span v-if="detail.prompt_tokens || detail.completion_tokens">
          tokens in {{ detail.prompt_tokens }} / out {{ detail.completion_tokens }}
        </span>
      </div>
    </div>

    <!-- 我的提问 -->
    <div class="sd-panel">
      <p class="ld__sec-title"><MessageCircle :size="13" /> 我的输入</p>
      <div class="ld__input">
        <p v-if="detail.user_input" class="ld__sec-body">{{ detail.user_input }}</p>
        <p v-if="detail.energy_level || detail.available_time || detail.mood" class="sd-xs sd-dim ld__state">
          <template v-if="detail.energy_level">精力：{{ detail.energy_level }}</template>
          <template v-if="detail.available_time"> · 时间：{{ detail.available_time }}</template>
          <template v-if="detail.mood"> · 此刻补充：{{ detail.mood }}</template>
        </p>
        <p v-if="!detail.user_input && !detail.energy_level && !detail.available_time && !detail.mood" class="sd-dim ld__sec-body">
          （无文本输入，仅发起提问）
        </p>
      </div>
    </div>

    <!-- 最终提示词 -->
    <div class="sd-panel">
      <div class="ld__sec-head">
        <p class="ld__sec-title"><Terminal :size="13" /> 最终提示词</p>
        <button v-if="messages.length" class="ld__toggle" @click="showRawPrompt = !showRawPrompt">
          {{ showRawPrompt ? '分段' : '原文' }}
        </button>
      </div>
      <template v-if="messages.length && !showRawPrompt">
        <details v-for="(m, i) in messages" :key="i" class="ld__msg" :class="m.role">
          <summary>{{ roleLabel(m.role) }}</summary>
          <pre class="ld__pre">{{ m.content }}</pre>
        </details>
      </template>
      <pre v-else-if="detail.prompt_text" class="ld__pre">{{ detail.prompt_text }}</pre>
      <p v-else class="sd-xs sd-dim">{{ detail.fallback_reason || '（未生成提示词）' }}</p>
    </div>

    <!-- AI 回答 -->
    <div class="sd-panel">
      <p class="ld__sec-title"><Bot :size="13" /> AI 回答</p>

      <!-- 兜底 -->
      <template v-if="resp.kind === 'fallback'">
        <div class="ld__fallback">
          <AlertTriangle :size="14" class="sd-alert-c" />
          <p class="sd-xs">{{ resp.data.message }}</p>
        </div>
      </template>

      <!-- 建议 -->
      <template v-else-if="resp.kind === 'suggestion'">
        <div class="ld__primary">
          <p class="ld__action">{{ resp.data.primary.action }}</p>
          <p class="sd-xs sd-dim ld__chips">
            {{ resp.data.primary.category }} · {{ resp.data.primary.priority }}优先级 · {{ resp.data.primary.estimated_minutes }} 分钟
          </p>
          <p class="sd-xs ld__reason"><span class="sd-dim">理由：</span>{{ resp.data.primary.reason }}</p>
          <p class="sd-xs ld__reason"><span class="sd-dim">匹配：</span>{{ resp.data.primary.fit_reason }}</p>
        </div>
        <template v-if="resp.data.alternatives?.length">
          <p class="sd-xs sd-dim ld__alt-title">备选</p>
          <p v-for="(a, i) in resp.data.alternatives" :key="i" class="sd-xs ld__alt">
            {{ i + 1 }}. {{ a.action }}（{{ a.estimated_minutes }} 分钟）
          </p>
        </template>
        <p v-if="resp.data.not_recommend" class="sd-xs sd-dim ld__reason">不推荐：{{ resp.data.not_recommend }}</p>
      </template>

      <!-- 步骤 -->
      <template v-else-if="resp.kind === 'steps'">
        <div v-for="(s, i) in resp.data" :key="i" class="ld__step">
          <span class="ld__step-no">{{ i + 1 }}</span>
          <div>
            <p class="sd-sm">{{ s.title }}</p>
            <p class="sd-xs sd-dim">完成标准：{{ s.done_when }} · {{ s.minutes }} 分钟</p>
          </div>
        </div>
      </template>

      <p v-else class="sd-xs sd-dim">（无有效 AI 返回）</p>
    </div>

    <!-- 会话后续 -->
    <div v-if="detail.chosen_action || detail.feedback || detail.steps.length" class="sd-panel">
      <p class="ld__sec-title"><ListChecks :size="13" /> 会话后续</p>
      <p v-if="detail.chosen_action" class="sd-xs ld__reason"><span class="sd-dim">最终选择：</span>{{ detail.chosen_action }}</p>
      <p v-if="detail.feedback" class="sd-xs ld__reason"><span class="sd-dim">反馈：</span>{{ detail.feedback }}</p>
      <div v-if="detail.steps.length" class="ld__steps">
        <p class="sd-xs sd-dim" style="margin-bottom: 6px">步骤拆解（{{ detail.steps.length }} 步）：</p>
        <p v-for="(s, i) in detail.steps" :key="s.id" class="sd-xs ld__step-sm">
          {{ i + 1 }}. {{ s.title }}
          <span class="sd-dim">— {{ s.done_when }}</span>
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ld__bar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}
.ld__back {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border: 1px solid var(--sd-border);
  border-radius: var(--sd-radius);
  background: transparent;
  color: var(--sd-text-dim);
  cursor: pointer;
}
.ld__title {
  font-size: 20px;
}
.ld__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.ld__meta2 {
  display: flex;
  justify-content: space-between;
}
.ld__tag {
  padding: 2px 7px;
  font-size: 11px;
  border: 1px solid var(--sd-border);
  border-radius: 2px;
  color: var(--sd-text-dim);
}
.ld__tag--ok {
  color: var(--sd-done);
  border-color: color-mix(in srgb, var(--sd-done) 45%, transparent);
}
.ld__tag--warn {
  color: var(--sd-alert);
  border-color: color-mix(in srgb, var(--sd-alert) 45%, transparent);
}
.ld__tag--alt {
  color: var(--sd-cool);
}
.ld__sec-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.ld__sec-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: var(--sd-font-title);
  font-size: 14px;
  font-weight: 700;
  margin-bottom: 10px;
}
.ld__toggle {
  border: 1px solid var(--sd-border);
  background: transparent;
  color: var(--sd-text-dim);
  border-radius: 2px;
  font-size: 11px;
  padding: 2px 8px;
  cursor: pointer;
  margin-bottom: 10px;
}
.ld__sec-body {
  font-size: 14px;
  white-space: pre-wrap;
}
.ld__input {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.ld__state {
  padding: 6px 10px;
  background: var(--sd-bg);
  border: 1px dashed var(--sd-border);
  border-radius: var(--sd-radius);
  line-height: 1.5;
}
.ld__msg {
  border: 1px solid var(--sd-border);
  border-radius: var(--sd-radius);
  margin-bottom: 8px;
  overflow: hidden;
}
.ld__msg summary {
  padding: 8px 12px;
  cursor: pointer;
  font-size: 12px;
  color: var(--sd-text-dim);
  user-select: none;
}
.ld__msg.system summary {
  background: color-mix(in srgb, var(--sd-cool) 10%, transparent);
}
.ld__msg.human summary {
  background: color-mix(in srgb, var(--sd-action) 10%, transparent);
}
.ld__pre {
  margin: 0;
  padding: 10px 12px;
  font-family: var(--sd-font-mono);
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  background: var(--sd-bg);
  border-top: 1px solid var(--sd-border);
}
.ld__fallback {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  color: var(--sd-alert);
  padding: 8px;
  border: 1px dashed color-mix(in srgb, var(--sd-alert) 55%, transparent);
  border-radius: var(--sd-radius);
}
.ld__primary {
  border-left: 3px solid var(--sd-action);
  padding: 2px 0 2px 12px;
}
.ld__action {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 4px;
}
.ld__chips {
  margin-bottom: 8px;
}
.ld__reason {
  margin-bottom: 6px;
  line-height: 1.5;
}
.ld__alt-title {
  margin: 10px 0 4px;
}
.ld__alt {
  margin-bottom: 3px;
  padding-left: 12px;
}
.ld__step {
  display: flex;
  gap: 10px;
  margin-bottom: 10px;
}
.ld__step-no {
  flex: none;
  width: 20px;
  height: 20px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-family: var(--sd-font-mono);
  border: 1px solid var(--sd-cool);
  border-radius: 3px;
  color: var(--sd-cool);
}
.ld__steps {
  margin-top: 8px;
}
.ld__step-sm {
  line-height: 1.7;
}
</style>
