<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'
import { Target, CircleDashed, MessageCircle, ListTodo, UserRound } from 'lucide-vue-next'
const route = useRoute()
const router = useRouter()
const items = [
  { name: 'goals', label: '目标', icon: Target, path: '/' },
  { name: 'home', label: '今天', icon: CircleDashed, path: '/today' },
  { name: 'ask', label: '问一下', icon: MessageCircle, path: '/today#question' },
  { name: 'todos', label: '待办', icon: ListTodo, path: '/todos' },
  { name: 'settings', label: '我的', icon: UserRound, path: '/settings' },
]
function active(name: string) {
  if (name === 'goals') return String(route.name).startsWith('goal')
  if (name === 'settings') return ['settings', 'logs', 'log-detail'].includes(String(route.name))
  return route.name === name
}
async function ask() {
  await router.push('/today#question')
  document.getElementById('today-question')?.focus()
}
</script>
<template>
  <nav class="app-nav" aria-label="主导航">
    <RouterLink to="/" class="app-brand" aria-label="Self-Drive 目标首页">
      <span class="brand-mark"><Target :size="22" :stroke-width="1.6" /></span>
      <span>Self-Drive<small>按自己的节奏走。</small></span>
    </RouterLink>
    <template v-for="item in items" :key="item.name">
      <button v-if="item.name === 'ask'" class="app-nav-item app-nav-ask" @click="ask">
        <span class="ask-mark"><MessageCircle :size="22" :stroke-width="1.7" /></span><span>问一下</span>
      </button>
      <RouterLink v-else :to="item.path" class="app-nav-item" :aria-current="active(item.name) ? 'page' : undefined">
        <component :is="item.icon" :size="22" :stroke-width="1.7" /><span>{{ item.label }}</span>
      </RouterLink>
    </template>
    <p class="nav-footer">每一步，都算数。</p>
  </nav>
</template>
<style scoped>
.app-nav { position: fixed; left: 0; right: 0; bottom: 0; z-index: 30; display: grid; grid-template-columns: repeat(5, 1fr); padding: 8px 12px max(8px, env(safe-area-inset-bottom)); background: #171823f5; border-top: 1px solid var(--line); backdrop-filter: blur(20px); }
.app-brand, .nav-footer { display: none; }
.app-nav-item { min-height: 60px; border: 0; background: transparent; color: var(--muted); display: flex; flex-direction: column; justify-content: center; align-items: center; gap: 5px; font-size: 11px; border-radius: 14px; }
.app-nav-item[aria-current=page] { color: var(--accent); }
.ask-mark { background: var(--action); border-radius: 16px; width: 48px; height: 40px; display: grid; place-items: center; color: #fff; }
.app-nav-ask { color: var(--secondary); }
@media (min-width: 1000px) {
  .app-nav { width: 216px; top: 0; bottom: 0; right: auto; left: max(0px, calc((100vw - 1440px) / 2)); display: flex; flex-direction: column; gap: 10px; border-top: 0; border-right: 1px solid var(--line); padding: 36px 20px; background: var(--canvas); }
  .app-brand { display: flex; gap: 12px; align-items: center; font-size: 18px; font-weight: 600; letter-spacing: -.04em; margin: 4px 0 42px; }
  .brand-mark { color: var(--accent); display: grid; place-items: center; width: 40px; height: 40px; background: var(--accent-soft); border-radius: 14px; }
  .app-brand small { display: block; color: var(--muted); font-weight: 400; font-size: 11px; letter-spacing: 0; margin-top: 4px; }
  .app-nav-item { min-height: 52px; justify-content: flex-start; flex-direction: row; font-size: 14px; gap: 14px; padding: 0 16px; }
  .app-nav-item[aria-current=page] { background: var(--accent-soft); }
  .app-nav-ask { order: 1; margin-top: 24px; padding: 0 12px; background: var(--action); color: white; }
  .ask-mark { width: 28px; background: transparent; }
  .nav-footer { display: block; order: 2; margin-top: auto; font-size: 11px; color: var(--muted); padding: 24px 16px 0; }
}
</style>
