/** API 封装：统一 baseURL、超时与错误提示。 */
import axios from 'axios'
import { showToast } from 'vant'
import 'vant/lib/toast/style'
import { apiConfig } from '@/platform/runtime'
import { ApiConfigurationError } from '@/platform/api-config'
import { clearSession, getToken } from '@/auth'
import type {
  Profile,
  ProfileInput,
  Stage,
  StageInput,
  Suggestion,
  SuggestionRequest,
  Step,
  Todo,
  TodoInput,
  Summary,
  AiCallListItem,
  AiCallDetail,
} from '@/types'

export const http = axios.create({
  // 开发时走 Vite 代理（见 vite.config.ts server.proxy）；部署时同源
  baseURL: apiConfig.baseUrl || undefined,
  timeout: 70000,
})

http.interceptors.request.use((config) => {
  if (!apiConfig.baseUrl) throw new ApiConfigurationError(apiConfig.error || undefined)
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

http.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && err.config?.url !== '/auth/login') {
      clearSession()
      window.dispatchEvent(new Event('selfdrive:unauthorized'))
    }
    const detail = err.response?.data?.detail
    showToast(err instanceof ApiConfigurationError
      ? err.message
      : typeof detail === 'string' ? detail : '请求失败，请检查后端服务')
    return Promise.reject(err)
  },
)

export const api = {
  // 健康检查
  health: () => http.get<{ ok: boolean; ai_configured: boolean; model: string }>('/health').then(r => r.data),

  // L1 / L2
  getProfile: () => http.get<Profile>('/profile').then(r => r.data),
  saveProfile: (data: ProfileInput) => http.put<Profile>('/profile', data).then(r => r.data),
  getStage: () => http.get<Stage>('/stages/current').then(r => r.data),
  saveStage: (data: StageInput) => http.post<Stage>('/stages', data).then(r => r.data),

  // 建议 / 步骤
  createSuggestion: (data: SuggestionRequest, sessionId?: number) =>
    http
      .post<Suggestion>('/suggestions', data, { params: sessionId ? { session_id: sessionId } : {} })
      .then(r => r.data),
  choose: (sessionId: number, action?: string, feedback?: string) =>
    http.post(`/suggestions/${sessionId}/choose`, { action, feedback }).then(r => r.data),
  createSteps: (sessionId: number, action: string, regenerate = false) =>
    http.post<{ steps: Step[] }>(`/suggestions/${sessionId}/steps`, null, {
      params: { action, ...(regenerate ? { regenerate: true } : {}) },
    }).then(r => r.data),
  getSteps: (sessionId: number, action?: string) =>
    http.get<Step[]>(`/suggestions/${sessionId}/steps`, { params: action ? { action } : {} }).then(r => r.data),
  completeStep: (stepId: number) =>
    http.post<Step>(`/steps/${stepId}/complete`).then(r => r.data),

  // 待办池
  listTodos: (status?: 'open' | 'done') =>
    http.get<Todo[]>('/todos', { params: { status } }).then(r => r.data),
  createTodo: (data: TodoInput) => http.post<Todo>('/todos', data).then(r => r.data),
  completeTodo: (id: number) => http.post<Todo>(`/todos/${id}/complete`).then(r => r.data),

  // 完成记录 / 概览
  createCompletion: (sessionId: number | null, actionTitle: string, category: string, sourceTodoId?: number | null) =>
    http.post('/completions', {
      session_id: sessionId,
      action_title: actionTitle,
      category,
      ...(sourceTodoId ? { source_todo_id: sourceTodoId } : {}),
    }).then(r => r.data),
  getSummary: () => http.get<Summary>('/summary').then(r => r.data),

  // AI 追溯日志
  getLogs: (limit = 50, offset = 0) =>
    http.get<AiCallListItem[]>('/logs', { params: { limit, offset } }).then(r => r.data),
  getLogDetail: (id: number) => http.get<AiCallDetail>(`/logs/${id}`).then(r => r.data),
}
