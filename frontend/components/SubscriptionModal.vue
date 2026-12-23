<script setup>
import { X, Sparkles } from 'lucide-vue-next'
defineProps({ open: Boolean })
const emit = defineEmits(['close'])
const features = [
  'Умная фильтрация повторяющихся и шумных сообщений',
  'История дайджестов за 30 дней',
  'Приоритетные обновления для важных групп',
  'Несколько источников сообщений в одном дайджесте',
]
</script>

<template>
  <div v-if="open" class="modal-backdrop" @click.self="emit('close')">
    <section class="modal subscription-modal">
      <button class="modal-close" aria-label="Закрыть" @click="emit('close')"><X /></button>
      <Sparkles :size="34" />
      <p class="eyebrow">DAY NEWS PRO</p>
      <h2>Больше смысла, меньше шума</h2>
      <p>Новые возможности для тех, кто хочет держать все важное под рукой.</p>
      <ul><li v-for="feature in features" :key="feature">{{ feature }}</li></ul>
      <button class="primary" @click="emit('close')">Попробовать бесплатно</button>
      <small>Сейчас это демонстрационное окно — оплату подключим позже.</small>
    </section>
  </div>
</template>
