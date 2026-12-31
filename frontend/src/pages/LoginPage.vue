<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowUpRight, Eye, EyeOff, LockKeyhole } from 'lucide-vue-next'
import { http } from '@/api'
import { getToken, loginDestination, saveSession, type LoginSession } from '@/auth'

const route = useRoute()
const router = useRouter()
const username = ref('admin')
const password = ref('')
const visible = ref(false)
const busy = ref(false)
const error = ref('')

async function submit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const { data } = await http.post<LoginSession>('/auth/login', { username: username.value, password: password.value })
    saveSession(data)
    password.value = ''
    await router.replace(loginDestination(route.query.redirect))
  } catch (cause) {
    const detail = (cause as { response?: { data?: { detail?: unknown } } }).response?.data?.detail
    error.value = typeof detail === 'string' ? detail : '暂时无法登录，请检查网络后重试。'
  } finally {
    busy.value = false
  }
}

async function retry() {
  busy.value = true
  try { await router.replace(loginDestination(route.query.redirect)) }
  finally { busy.value = false }
}
</script>

<template>
  <section class="login">
    <div class="login__intro">
      <a class="login__brand" href="/login"><span class="login__mark">S<span> / </span>D</span> SELF DRIVE</a>
      <div class="login__heading">
        <p class="login__eyebrow">给自己一点向前的空间</p>
        <h1>从这里，<br />继续往前。</h1>
        <p class="login__description">你的目标、想法与每一个小进展，<br />都在这里等你。</p>
      </div>
      <p class="login__footer">一点一点，走向你想要的生活。</p>
    </div>
    <div class="login__form-area">
      <form class="login__form" @submit.prevent="submit">
        <div class="login__icon"><LockKeyhole :size="23" :stroke-width="1.5" /></div>
        <h2>欢迎回来</h2>
        <p class="login__hint">登录你的私人空间</p>
        <label class="n-field"><span>账号</span><input v-model="username" autocomplete="username" required maxlength="80" :disabled="busy" /></label>
        <label class="n-field"><span>密码</span>
          <span class="login__password">
            <input v-model="password" :type="visible ? 'text' : 'password'" autocomplete="current-password" required maxlength="256" :disabled="busy" />
            <button type="button" :aria-label="visible ? '隐藏密码' : '显示密码'" :aria-pressed="visible" @click="visible = !visible"><component :is="visible ? EyeOff : Eye" :size="18" /></button>
          </span>
        </label>
        <p v-if="error" role="alert" class="login__error">{{ error }}</p>
        <button class="login__submit" type="submit" :disabled="busy">{{ busy ? '正在连接…' : '进入我的空间' }}<ArrowUpRight :size="20" /></button>
        <button v-if="getToken()" type="button" class="login__retry" :disabled="busy" @click="retry">网络已恢复？重试现有登录</button>
        <p class="login__remember">此设备保持登录 30 天，可随时在“我的”中退出。</p>
      </form>
    </div>
  </section>
</template>

<style scoped>
.login { min-height: 100dvh; display: grid; grid-template-columns: 1fr 1fr; color: var(--text); background: var(--canvas); }
.login__intro { padding: 60px clamp(32px, 7vw, 112px); display: flex; flex-direction: column; background: #171620; border-right: 1px solid var(--line); }
.login__brand { display: flex; align-items: center; gap: 18px; font-size: 10px; letter-spacing: .2em; color: var(--secondary); }
.login__mark { font-size: 23px; letter-spacing: -.08em; color: var(--text); font-weight: 600; }
.login__mark span { color: var(--accent); font-weight: 300; }
.login__heading { margin: auto 0; padding: 80px 0; }
.login__eyebrow { font-size: 12px; color: var(--accent); margin-bottom: 28px; letter-spacing: .1em; }
.login h1 { font-size: clamp(38px, 4.2vw, 66px); line-height: 1.3; font-weight: 500; letter-spacing: -.055em; }
.login__description { margin-top: 30px; font-size: 14px; line-height: 2; color: var(--secondary); }
.login__footer { font-size: 11px; color: var(--muted); }
.login__form-area { display: grid; place-items: center; padding: 48px 28px; }
.login__form { width: min(100%, 352px); display: grid; gap: 22px; }
.login__icon { width: 48px; height: 48px; border: 1px solid #3c344d; border-radius: 16px; display: grid; place-items: center; color: var(--accent); margin-bottom: 6px; }
.login h2 { font-size: 29px; letter-spacing: -.04em; font-weight: 500; }
.login__hint { color: var(--secondary); font-size: 13px; margin-top: -12px; margin-bottom: 12px; }
.login__password { display: flex; position: relative; }
.login__password input { padding-right: 48px; }
.login__password button { position: absolute; right: 2px; top: 2px; bottom: 2px; width: 44px; border: 0; background: transparent; color: var(--secondary); display: grid; place-items: center; }
.login__submit { border: 0; background: var(--accent); color: #17121f; padding: 16px 18px; border-radius: 14px; display: flex; align-items: center; justify-content: space-between; font-weight: 600; font-size: 14px; margin-top: 4px; }
.login__remember { color: var(--muted); font-size: 11px; line-height: 1.8; }
.login__error { font-size: 13px; color: var(--danger); }
.login__retry { border: 0; background: transparent; color: var(--accent); font-size: 12px; text-align: left; }
@media (max-width: 700px) { .login { grid-template-columns: 1fr; } .login__intro { padding: max(28px, env(safe-area-inset-top)) 28px 0; background: transparent; border: 0; } .login__heading { padding: 48px 0 0; } .login h1 { font-size: 36px; } .login__eyebrow, .login__description, .login__footer { display: none; } .login__form-area { padding: 32px 28px max(40px, env(safe-area-inset-bottom)); place-items: start center; } .login__form { width: min(100%, 400px); } .login__icon { display: none; } .login h2 { font-size: 19px; } .login__hint { margin-bottom: 0; } }
</style>
