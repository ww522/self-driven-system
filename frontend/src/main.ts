import { createApp } from 'vue'
import { createPinia } from 'pinia'
import './style.css'
import './styles/nocturne.css'
import App from './App.vue'
import router from './router'
import { registerNativeLifecycle } from '@/platform/lifecycle'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
void registerNativeLifecycle(router)
