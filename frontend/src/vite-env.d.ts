/// <reference types="vite/client" />

declare const __NATIVE_BUILD__: boolean
declare const __ALLOW_INSECURE_API__: boolean

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string
}
