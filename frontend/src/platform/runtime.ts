import { Capacitor } from '@capacitor/core'
import { resolveApiConfig } from './api-config'

export const runtime = Object.freeze({
  platform: Capacitor.getPlatform(),
  native: Capacitor.isNativePlatform(),
  nativeBuild: __NATIVE_BUILD__,
  allowInsecureApi: __ALLOW_INSECURE_API__,
})

export const apiConfig = resolveApiConfig({
  native: runtime.native || runtime.nativeBuild,
  allowInsecure: runtime.allowInsecureApi,
  configuredUrl: import.meta.env.VITE_API_BASE_URL,
})
