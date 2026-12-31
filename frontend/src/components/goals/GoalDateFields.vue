<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { DatePrecision } from '@/types/goals'
const props = defineProps<{ date: string | null; precision: DatePrecision; prefix: string }>()
const emit = defineEmits<{ 'update:date': [value: string | null]; 'update:precision': [value: DatePrecision] }>()
const year = ref('')
const quarter = ref('')
watch(() => props.date, value => {
  if (value) { year.value = value.slice(0, 4); quarter.value = String(Math.ceil(Number(value.slice(5, 7)) / 3)) }
}, { immediate: true })
const month = computed(() => props.date?.slice(0, 7) || '')
function changePrecision(event: Event) {
  const value = (event.target as HTMLSelectElement).value as DatePrecision
  emit('update:precision', value)
  if (value === 'none') { emit('update:date', null); year.value = ''; quarter.value = '' }
}
function changeDate(event: Event, isMonth = false) {
  const value = (event.target as HTMLInputElement).value
  emit('update:date', value ? (isMonth ? `${value}-01` : value) : null)
}
function changeQuarter() {
  const valid = year.value && quarter.value
  emit('update:date', valid ? `${String(year.value).padStart(4, '0')}-${String((Number(quarter.value) - 1) * 3 + 1).padStart(2, '0')}-01` : null)
}
</script>
<template>
  <div class="n-stack">
    <label class="n-field"><span>目标日期精度</span>
      <select :id="`${prefix}-precision`" :value="precision" @change="changePrecision">
        <option value="none">日期未定</option><option value="day">具体到日</option><option value="month">具体到月</option><option value="quarter">具体到季度</option>
      </select>
    </label>
    <label v-if="precision === 'day'" class="n-field"><span>目标日期</span>
      <input :id="`${prefix}-date`" type="date" :value="date || ''" required @input="changeDate($event)" />
    </label>
    <label v-if="precision === 'month'" class="n-field"><span>目标月份</span>
      <input :id="`${prefix}-month`" type="month" :value="month" required @input="changeDate($event, true)" />
    </label>
    <div v-if="precision === 'quarter'" class="n-fields">
      <label class="n-field"><span>年份</span><input v-model="year" :id="`${prefix}-year`" type="number" min="1" max="9999" required placeholder="例如 2030" @input="changeQuarter" /></label>
      <label class="n-field"><span>季度</span><select v-model="quarter" :id="`${prefix}-quarter`" required @change="changeQuarter">
        <option value="" disabled>选择季度</option><option v-for="value in 4" :key="value" :value="String(value)">第 {{ value }} 季度</option>
      </select></label>
    </div>
    <p class="n-muted">月份与季度按原精度显示，不会作为你指定的某一天。</p>
  </div>
</template>
