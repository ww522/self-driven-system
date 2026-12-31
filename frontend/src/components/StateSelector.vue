<script setup lang="ts">
import { ref } from 'vue'
import type { EnergyLevel, AvailableTime } from '@/types'

const emit = defineEmits<{
  (e: 'change', value: { energy?: EnergyLevel; time?: AvailableTime; mood?: string }): void
}>()

const energy = ref<EnergyLevel | undefined>()
const time = ref<AvailableTime | undefined>()
const mood = ref('')

const energyOptions: EnergyLevel[] = ['高', '中', '低']
const timeOptions: AvailableTime[] = ['30分钟内', '1-2小时', '半天']

function toggleEnergy(v: EnergyLevel) {
  energy.value = energy.value === v ? undefined : v
  emitChange()
}
function toggleTime(v: AvailableTime) {
  time.value = time.value === v ? undefined : v
  emitChange()
}
function onMood() {
  emitChange()
}
function emitChange() {
  emit('change', {
    energy: energy.value,
    time: time.value,
    mood: mood.value.trim() || undefined,
  })
}
</script>

<template>
  <div class="sd-lever-panel">
    <div class="sd-lever-row">
      <span class="sd-lever-label">精力</span>
      <div class="sd-lever">
        <button
          v-for="v in energyOptions"
          :key="v"
          class="sd-lever__item"
          :class="{ 'sd-lever__item--on': energy === v }"
          @click="toggleEnergy(v)"
        >{{ v }}</button>
      </div>
    </div>

    <div class="sd-lever-row">
      <span class="sd-lever-label">时间</span>
      <div class="sd-lever">
        <button
          v-for="v in timeOptions"
          :key="v"
          class="sd-lever__item"
          :class="{ 'sd-lever__item--on': time === v }"
          @click="toggleTime(v)"
        >{{ v }}</button>
      </div>
    </div>

    <div class="sd-lever-row sd-lever-row--mood">
      <span class="sd-lever-label">此刻补充</span>
      <input
        v-model="mood"
        class="sd-mood"
        placeholder="可选，心情或一句话情景，如：烦躁 / 周末晚上想干点正事"
        maxlength="60"
        @input="onMood"
      />
    </div>
  </div>
</template>

<style scoped>
.sd-lever-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.sd-lever-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.sd-lever-label {
  width: 32px;
  flex: none;
  font-size: 13px;
  color: var(--sd-text-dim);
}

.sd-lever {
  flex: 1;
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  gap: 6px;
}

.sd-lever__item {
  height: 38px;
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  background: var(--sd-panel);
  color: var(--sd-text-dim);
  font-size: 13px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s;
  user-select: none;
}

.sd-lever__item--on {
  background: var(--sd-panel-hi);
  border-color: var(--sd-action);
  color: var(--sd-action);
  box-shadow: inset 0 0 0 1px var(--sd-action);
}

.sd-lever-row--mood input {
  flex: 1;
  height: 38px;
  padding: 0 12px;
  background: var(--sd-panel);
  border: 1px solid var(--sd-border);
  border-radius: 3px;
  color: var(--sd-text);
  font-size: 13px;
  outline: none;
}

.sd-lever-row--mood input:focus {
  border-color: var(--sd-action);
}
</style>
