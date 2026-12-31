<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { Plus, RefreshCw, Target } from 'lucide-vue-next'
import { useGoalsStore } from '@/stores/goals'
import GoalList from '@/components/goals/GoalList.vue'
import GoalRenderer from '@/components/goals/GoalRenderer.vue'
const store = useGoalsStore()
const current = computed(() => store.goals.filter(goal => !['paused', 'archived', 'achieved'].includes(goal.status)))
const saved = computed(() => store.goals.filter(goal => ['paused', 'archived', 'achieved'].includes(goal.status)))
onMounted(() => store.load())
</script>
<template>
  <section>
    <header class="n-header"><div><div class="n-eyebrow">Your direction</div><h1>目标</h1><p>让眼前这一步，有一个长期坐标。</p></div>
      <RouterLink to="/goals/new" class="n-icon-button n-icon-button--accent" aria-label="新建目标"><Plus :size="22" /></RouterLink>
    </header>
    <div v-if="store.error" class="n-error" role="alert">{{ store.error }}<button class="n-text-button" :disabled="store.loading" @click="store.load(true)">重新加载</button></div>
    <div v-if="store.loading && !store.data" class="n-loading" role="status">正在读取你的目标…</div>
    <template v-else-if="store.data">
      <div class="goals-intro n-row"><p><strong>{{ current.length }}</strong> 个方向，按自己的节奏走。</p><button class="n-text-button" aria-label="刷新目标" :disabled="store.loading || store.saving" @click="store.load(true)"><RefreshCw :size="16" /></button></div>
      <GoalRenderer v-if="current.length" :goals="current" :today="store.data.today" />
      <div v-else class="n-empty"><Target :size="40" :stroke-width="1.3" /><h2>留一个想去的方向。</h2><p>不必有精确日期，也不用一次规划完整。一个名字，就能成为起点。</p><RouterLink to="/goals/new" class="n-button">记一个目标<Plus :size="18" /></RouterLink></div>
      <details v-if="saved.length" class="n-archive"><summary>收纳区 · {{ saved.length }} 个已达成、暂停或封存的目标</summary><GoalList :goals="saved" /></details>
      <p class="goals-note n-caption">目标可以随时改日期、暂停或重新开始。这里没有失败的一栏。</p>
    </template>
  </section>
</template>
<style scoped>
.goals-intro { margin-bottom: 20px; color: var(--secondary); font-size: 14px; }
.goals-intro strong { color: var(--text); font-size: 30px; font-weight: 500; margin-right: 5px; letter-spacing: -.05em; }
.goals-note { margin: 28px 0; max-width: 38em; }
</style>
