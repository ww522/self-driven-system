<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppTabbar from '@/components/AppTabbar.vue'

const route = useRoute()

// Onboarding 作为设置页的子模块进入，不占主流程
const isOnboarding = computed(() => route.name === 'onboarding')
const showTabbar = computed(() => !isOnboarding.value && route.name !== 'login')
const isGoalRoute = computed(() => String(route.name).startsWith('goal'))
</script>

<template>
  <div class="sd-shell" :class="{ 'sd-shell--login': route.name === 'login' }">
    <a class="skip-link" href="#main-content">跳到内容</a>
    <main id="main-content" class="app-content" :class="{ 'app-content--legacy': !isGoalRoute }">
      <router-view :key="route.path" />
    </main>
    <AppTabbar v-if="showTabbar" />
  </div>
</template>

<style>
.sd-shell.sd-shell--login { padding: 0; }
.sd-shell--login .app-content { max-width: none; padding: 0; }
</style>
