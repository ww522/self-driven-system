import { defineConfig, loadEnv } from 'vite'
import { resolveApiConfig } from './src/platform/api-config'
import vue from '@vitejs/plugin-vue'
import path from 'path'
import Components from 'unplugin-vue-components/vite'
import { VantResolver } from '@vant/auto-import-resolver'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const nativeBuild = mode === 'native' || mode === 'native-debug'
  const configuredUrl = loadEnv(mode, process.cwd(), 'VITE_').VITE_API_BASE_URL
  const allowInsecure = mode === 'native-debug' || mode === 'development'
  const apiConfig = resolveApiConfig({ native: nativeBuild, allowInsecure, configuredUrl })
  if (configuredUrl?.trim() && apiConfig.error) throw new Error(apiConfig.error)
  return {
    define: {
      __NATIVE_BUILD__: JSON.stringify(nativeBuild),
      __ALLOW_INSECURE_API__: JSON.stringify(allowInsecure),
    },
    build: {
      outDir: nativeBuild ? 'dist-native' : 'dist',
      emptyOutDir: true,
      sourcemap: 'hidden',
    },
    plugins: [
      vue(),
      // Vant 组件按需自动导入（样式随组件引入，便于主题覆盖）
      Components({
        resolvers: [VantResolver({ importStyle: true })],
      }),
    ],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './src'),
      },
    },
    server: {
      // 开发期把 /api 代理到本地 FastAPI（端口见 backend/.env）
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8000',
          changeOrigin: true,
        },
      },
    },
  }
})
