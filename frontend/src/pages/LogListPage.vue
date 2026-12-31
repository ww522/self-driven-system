<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, History, FileText, SplitSquareVertical } from 'lucide-vue-next'
import { api } from '@/api'
import type { AiCallListItem } from '@/types'

const router = useRouter()
const logs = ref<AiCallListItem[]>([])
const loading = ref(true)

onMounted(async () => {
  try {
    logs.value = await api.getLogs(100)
  } finally {
    loading.value = false
  }
})

const typeLabel = (t: string) => (t === 'steps' ? '步骤拆解' : 'AI 建议')
// 摘要：优先提问，其次情绪（可能是用户把话输在了情绪框），最后状态
function summaryOf(log: AiCallListItem): string {
  if (log.user_input) return log.user_input
  if (log.mood) return log.mood
  const parts: string[] = []
  if (log.energy_level) parts.push(`精力${log.energy_level}`)
  if (log.available_time) parts.push(log.available_time)
  return parts.length ? `仅状态：${parts.join(' · ')}` : '（无文本输入）'
}
</script>

<template>
  <div>
    <div class="ll__bar">
      <button class="ll__back" @click="router.push('/settings')">
        <ArrowLeft :size="18" />
      </button>
      <h1 class="sd-title ll__title">AI 追溯日志</h1>
    </div>

    <p class="sd-xs sd-dim ll__hint">
      每次提问 AI 的完整流程留痕：我的提问 → 最终提示词 → AI 回答
    </p>

    <div v-if="loading" class="sd-panel sd-xs sd-dim">读取中…</div>

    <div v-else-if="!logs.length" class="sd-panel ll__empty">
      <History :size="26" class="sd-dim" />
      <p class="sd-sm">还没有 AI 调用记录</p>
      <p class="sd-xs sd-dim">去首页向 AI 问一次，这里就会留下完整流程</p>
    </div>

    <button
      v-for="log in logs"
      :key="log.id"
      class="ll__card sd-panel"
      @click="router.push(`/logs/${log.id}`)"
    >
      <div class="ll__top">
        <span class="ll__time sd-mono sd-xs sd-dim">{{ log.created_at }}</span>
        <span class="sd-xs ll__tags">
          <span class="ll__tag" :class="log.call_type === 'steps' ? 'll__tag--alt' : ''">
            <SplitSquareVertical v-if="log.call_type === 'steps'" :size="11" style="vertical-align: -1px" />
            <FileText v-else :size="11" style="vertical-align: -1px" />
            {{ typeLabel(log.call_type) }}
          </span>
          <span v-if="log.fallback_reason" class="ll__tag ll__tag--warn">兜底</span>
          <span v-else class="ll__tag ll__tag--ok">正常</span>
        </span>
      </div>
      <p class="ll__q">{{ summaryOf(log) }}</p>
      <div class="ll__meta sd-xs sd-dim sd-mono">
        <span>{{ log.model }}</span>
        <span v-if="log.prompt_tokens || log.completion_tokens">in {{ log.prompt_tokens }} / out {{ log.completion_tokens }}</span>
        <span v-else>—</span>
      </div>
    </button>
  </div>
</template>

<style scoped>
.ll__bar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}
.ll__back {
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
.ll__title {
  font-size: 22px;
}
.ll__hint {
  margin-bottom: 12px;
}
.ll__empty {
  text-align: center;
  padding: 36px 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}
.ll__card {
  display: block;
  width: 100%;
  text-align: left;
  background: var(--sd-panel);
  cursor: pointer;
  transition: border-color 0.15s;
}
.ll__card:hover {
  border-color: var(--sd-cool);
}
.ll__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.ll__tags {
  display: inline-flex;
  gap: 6px;
}
.ll__tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 7px;
  font-size: 11px;
  border: 1px solid var(--sd-border);
  border-radius: 2px;
  color: var(--sd-text-dim);
}
.ll__tag--ok {
  color: var(--sd-done);
  border-color: color-mix(in srgb, var(--sd-done) 45%, transparent);
}
.ll__tag--warn {
  color: var(--sd-alert);
  border-color: color-mix(in srgb, var(--sd-alert) 45%, transparent);
}
.ll__tag--alt {
  color: var(--sd-cool);
}
.ll__q {
  font-size: 14px;
  margin-bottom: 8px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.ll__meta {
  display: flex;
  justify-content: space-between;
  gap: 8px;
}
</style>
