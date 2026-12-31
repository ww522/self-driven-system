import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import { http } from '@/api'
import { getToken, loginDestination } from '@/auth'

const routes: RouteRecordRaw[] = [
  { path: '/login', name: 'login', component: () => import('@/pages/LoginPage.vue') },
  {
    path: '/',
    name: 'goals',
    component: () => import('@/pages/GoalsPage.vue'),
  },
  { path: '/goals', redirect: '/' },
  { path: '/goals/new', name: 'goal-new', component: () => import('@/pages/GoalEditPage.vue') },
  { path: '/goals/:id/edit', name: 'goal-edit', component: () => import('@/pages/GoalEditPage.vue') },
  { path: '/goals/:id', name: 'goal-detail', component: () => import('@/pages/GoalDetailPage.vue') },
  {
    path: '/today',
    name: 'home',
    component: () => import('@/pages/HomePage.vue'),
  },
  {
    path: '/onboarding',
    name: 'onboarding',
    component: () => import('@/pages/Onboarding.vue'),
  },
  {
    path: '/todos',
    name: 'todos',
    component: () => import('@/pages/TodosPage.vue'),
  },
  {
    path: '/settings',
    name: 'settings',
    component: () => import('@/pages/SettingsPage.vue'),
  },
  {
    path: '/logs',
    name: 'logs',
    component: () => import('@/pages/LogListPage.vue'),
  },
  {
    path: '/logs/:id',
    name: 'log-detail',
    component: () => import('@/pages/LogDetailPage.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    return to.hash ? { el: to.hash, top: 20 } : { top: 0 }
  },
})

// 首次进入必须由服务端确认会话；网络故障保留 token，允许登录页重试。
let verifiedToken: string | null = null
router.beforeEach(async (to) => {
  const token = getToken()
  if (token && token !== verifiedToken) {
    try {
      await http.get('/auth/me')
      verifiedToken = token
    } catch {
      return to.name === 'login' ? true : { name: 'login', query: { redirect: to.fullPath } }
    }
  }
  if (to.name === 'login') return token && verifiedToken === token ? loginDestination(to.query.redirect) : true
  if (!token) return { name: 'login', query: { redirect: to.fullPath } }
})

window.addEventListener('selfdrive:unauthorized', () => {
  verifiedToken = null
  if (router.currentRoute.value.name !== 'login') {
    // 完整导航清除所有组件/Pinia 中的个人数据；保留待确认输入供本人重登后恢复。
    window.location.replace(`/login?redirect=${encodeURIComponent(router.currentRoute.value.fullPath)}`)
  }
})

export default router
