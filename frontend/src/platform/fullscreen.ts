let activeClose: (() => Promise<void>) | null = null
async function nativeOrientation() {
  const bridge = (globalThis as typeof globalThis & {
    Capacitor?: { isNativePlatform?: () => boolean }
  }).Capacitor
  if (!bridge?.isNativePlatform?.()) return null
  const { ScreenOrientation } = await import('@capacitor/screen-orientation')
  return ScreenOrientation
}
export function registerFullscreenExit(close: () => Promise<void>) { activeClose = close }
export function unregisterFullscreenExit(close: () => Promise<void>) { if (activeClose === close) activeClose = null }
export async function handleNativeBack() {
  if (!activeClose) return false
  await activeClose()
  return true
}
export async function enterTimelineFullscreen(element: HTMLElement): Promise<'browser' | 'window'> {
  const orientation = await nativeOrientation()
  if (orientation) {
    try { await orientation.lock({ orientation: 'landscape' }); return 'browser' }
    catch { return 'window' }
  }
  if (!element.requestFullscreen) return 'window'
  try { await element.requestFullscreen(); return 'browser' } catch { return 'window' }
}

export async function exitTimelineFullscreen(element: HTMLElement): Promise<void> {
  if (document.fullscreenElement === element) await document.exitFullscreen()
  const orientation = await nativeOrientation()
  if (orientation) {
    try { await orientation.unlock() } catch { /* 平台不支持时保持页面可用。 */ }
  }
}
