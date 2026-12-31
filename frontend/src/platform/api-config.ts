export interface ApiConfigInput {
  native: boolean
  allowInsecure: boolean
  configuredUrl?: string
}

export interface ApiConfig {
  baseUrl: string | null
  error: string | null
}

const configurationMessage = '后端服务地址尚未正确配置，请使用已配置服务的安装包'

function invalid(): ApiConfig {
  return { baseUrl: null, error: configurationMessage }
}

/** Public endpoint configuration only. Credentials must never be embedded in this URL. */
export function resolveApiConfig(input: ApiConfigInput): ApiConfig {
  const value = input.configuredUrl?.trim() || ''
  if (!value) return input.native ? invalid() : { baseUrl: '/api', error: null }

  if (value.startsWith('/') && !value.startsWith('//')) {
    return input.native || /[?#]/.test(value)
      ? invalid()
      : { baseUrl: value.replace(/\/+$/, '') || '/', error: null }
  }

  try {
    const url = new URL(value)
    if (url.username || url.password || url.search || url.hash) return invalid()
    if (url.protocol !== 'https:' && !(input.allowInsecure && url.protocol === 'http:')) return invalid()
    const loopback = /^(localhost|127(?:\.\d+){3}|0\.0\.0\.0|\[::1\]|10\.0\.2\.2)$/i.test(url.hostname)
    if (input.native && loopback && !input.allowInsecure) return invalid()
    const path = url.pathname.replace(/\/+$/, '')
    return { baseUrl: `${url.origin}${path}`, error: null }
  } catch {
    return invalid()
  }
}

export class ApiConfigurationError extends Error {
  constructor(message = configurationMessage) {
    super(message)
    this.name = 'ApiConfigurationError'
  }
}
