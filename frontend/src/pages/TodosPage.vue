<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Plus, Check } from 'lucide-vue-next'
import { showToast } from 'vant'
import 'vant/lib/toast/style'
import { api } from '@/api'
import type { Category, Priority, Todo } from '@/types'

const todos = ref<Todo[]>([])
const showDone = ref(false)
const title = ref('')
const priority = ref<Priority>('中')
const category = ref<Category>('其他')
const saving = ref(false)

const priorityOptions: Priority[] = ['高', '中', '低']
const categoryOptions: Category[] = ['生活琐事', '个人发展', '健康', '关系', '其他']

onMounted(load)

async function load() {
  try {
    todos.value = await api.listTodos()
  } catch {
    /* 后端未启动 */
  }
}

const openList = () => todos.value.filter(t => t.status === 'open')
const doneList = () => todos.value.filter(t => t.status === 'done')

async function add() {
  const t = title.value.trim()
  if (!t) return
  saving.value = true
  try {
    const todo = await api.createTodo({ title: t, category: category.value, priority: priority.value })
    todos.value.unshift(todo)
    title.value = ''
    priority.value = '中'
    showToast('已加入待办池')
  } finally {
    saving.value = false
  }
}

async function complete(todo: Todo) {
  const done = await api.completeTodo(todo.id)
  const i = todos.value.findIndex(x => x.id === todo.id)
  if (i >= 0) todos.value[i] = done
}

const lightClass = (p: string) =>
  p === '高' ? 'sd-light--high' : p === '中' ? 'sd-light--mid' : 'sd-light--low'
</script>

<template>
  <div>
    <h1 class="tp__title sd-title">待办池</h1>
    <p class="tp__sub sd-xs sd-dim">脑内杂事先倾倒进来，AI 建议会从这里取材</p>

    <!-- 新增 -->
    <div class="sd-panel sd-boot">
      <input
        v-model="title"
        class="tp__input"
        placeholder="想记什么？如：换床单 / 缴话费 / 想学的技术"
        maxlength="50"
        :disabled="saving"
        @keyup.enter="add"
      />
      <div class="tp__row">
        <div class="tp__levers">
          <button
            v-for="p in priorityOptions"
            :key="p"
            class="sd-lever__item"
            :class="{ 'sd-lever__item--on': priority === p }"
            style="flex: 1"
            @click="priority = p"
          >{{ p }}</button>
        </div>
        <select v-model="category" class="tp__select">
          <option v-for="c in categoryOptions" :key="c" :value="c">{{ c }}</option>
        </select>
        <button class="sd-trigger" style="width: 64px; height: 40px; font-size: 14px" :disabled="saving || !title.trim()" @click="add">
          <Plus :size="16" />
        </button>
      </div>
    </div>

    <!-- 未完成 -->
    <div class="sd-panel sd-boot" style="animation-delay: 0.05s">
      <div class="tp__head">
        <span class="sd-title sd-sm">未完成</span>
        <span class="sd-mono sd-xs sd-dim">{{ openList().length }}</span>
      </div>
      <div v-if="!openList().length" class="tp__empty sd-xs sd-dim">
        池子是空的——现在很清爽，或随手记一件。
      </div>
      <div v-else class="tp__list">
        <div v-for="t in openList()" :key="t.id" class="tp__item">
          <span class="sd-light" :class="lightClass(t.priority)" />
          <div class="tp__item-body">
            <p class="tp__item-title">{{ t.title }}</p>
            <p class="tp__item-meta sd-xs sd-dim">
              <span class="sd-tag">{{ t.category }}</span>
              <span v-if="t.estimated_minutes" class="sd-mono">约{{ t.estimated_minutes }}′</span>
            </p>
          </div>
          <button class="sd-check" @click="complete(t)">
            <Check :size="14" :stroke-width="3" />
          </button>
        </div>
      </div>
    </div>

    <!-- 已完成 -->
    <div class="sd-panel sd-boot" style="animation-delay: 0.1s">
      <button class="tp__head tp__head--btn" @click="showDone = !showDone">
        <span class="sd-title sd-sm">已完成</span>
        <span class="sd-mono sd-xs sd-dim">{{ doneList().length }} ▾</span>
      </button>
      <div v-if="showDone" class="tp__list">
        <div v-for="t in doneList()" :key="t.id" class="tp__item tp__item--done">
          <span class="sd-light sd-light--low" />
          <div class="tp__item-body">
            <p class="tp__item-title">{{ t.title }}</p>
            <p class="tp__item-meta sd-xs sd-dim">完成于 {{ t.completed_at }}</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tp__title {
  font-size: 24px;
  margin-bottom: 4px;
}

.tp__sub {
  margin-bottom: 14px;
}

.tp__input {
  width: 100%;
  height: 44px;
  padding: 0 12px;
  background: var(--sd-bg);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  color: var(--sd-text);
  font-size: 14px;
  outline: none;
  margin-bottom: 10px;
}

.tp__input:focus {
  border-color: var(--sd-action);
}

.tp__row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.tp__levers {
  flex: 1;
  display: flex;
  gap: 6px;
}

.tp__select {
  height: 40px;
  padding: 0 8px;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  color: var(--sd-text-dim);
  font-size: 13px;
  outline: none;
}

.tp__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
  border: none;
  background: none;
  width: 100%;
  cursor: pointer;
  padding: 0;
  color: var(--sd-text);
}

.tp__empty {
  text-align: center;
  padding: 18px 0;
}

.tp__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tp__item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: var(--sd-bg);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
}

.tp__item--done {
  opacity: 0.55;
}

.tp__item-title {
  font-size: 14px;
}

.tp__item--done .tp__item-title {
  text-decoration: line-through;
}

.tp__item-body {
  flex: 1;
  min-width: 0;
}

.tp__item-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 3px;
}
</style>
