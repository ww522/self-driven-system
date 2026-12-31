/** Web 与 Capacitor 共用 Bearer 会话；只保存随机 token，不保存登录密码。 */
const storageKey = 'selfdrive.auth.v1'
export interface LoginSession { token: string; username: string; expires_at: string }

export function getToken(): string | null {
  return localStorage.getItem(storageKey)
}

export function saveSession(session: LoginSession) {
  localStorage.setItem(storageKey, session.token)
}

export function clearSession() {
  localStorage.removeItem(storageKey)
}

export function loginDestination(value: unknown): string {
  return typeof value === 'string' && value.startsWith('/') && !value.startsWith('//')
    && !value.startsWith('/login') && !value.includes('\\') ? value : '/'
}

export function finishLogout() {
  clearSession()
  // 退出时丢弃本标签页尚未确认的录入快照，并卸载 Pinia 中的个人数据。
  for (const key of Object.keys(sessionStorage)) {
    if (key.startsWith('selfdrive.pending.')) sessionStorage.removeItem(key)
  }
  window.location.replace('/login')
}
