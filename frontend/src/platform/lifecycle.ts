import { App } from '@capacitor/app'
import { Capacitor } from '@capacitor/core'
import type { Router } from 'vue-router'
import { handleNativeBack } from './fullscreen'

export async function registerNativeLifecycle(router: Router) {
  if (!Capacitor.isNativePlatform()) return () => undefined
  const back = await App.addListener('backButton', async ({ canGoBack }) => {
    if (await handleNativeBack()) return
    if (canGoBack) await router.back()
    else await App.exitApp()
  })
  const state = await App.addListener('appStateChange', ({ isActive }) => {
    if (isActive) window.dispatchEvent(new Event('selfdrive:resume'))
  })
  return async () => { await back.remove(); await state.remove() }
}
