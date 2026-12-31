import { ref } from 'vue'

/** 仅保留尚未确认的新建请求，不以浏览器存储代替服务器业务数据。 */
export function useCreateIntent<T>(scope: string) {
  const storageKey = `selfdrive.pending.${scope}`
  const pending = ref<{ key: string; payload: T } | null>(null)
  const storageWarning = ref('')
  try {
    const saved = sessionStorage.getItem(storageKey)
    if (saved) pending.value = JSON.parse(saved)
  } catch {
    storageWarning.value = '浏览器未能恢复待确认请求；请核对服务器列表后再新建。'
  }

  function prepare(payload: T): { key: string; payload: T } {
    if (!pending.value) {
      pending.value = { key: crypto.randomUUID(), payload: JSON.parse(JSON.stringify(payload)) }
      try { sessionStorage.setItem(storageKey, JSON.stringify(pending.value)) } catch {
        storageWarning.value = '待确认请求仅保留在当前页面，请勿在保存确认前刷新。'
      }
    }
    return pending.value as { key: string; payload: T }
  }

  function clear() {
    pending.value = null
    try { sessionStorage.removeItem(storageKey) } catch { /* 内存内仍可完成本次操作。 */ }
  }

  function rejected(error: unknown) {
    const status = (error as { response?: { status?: number } }).response?.status
    if (status === 400 || status === 422) clear()
  }

  return { pending, storageWarning, prepare, clear, rejected }
}
