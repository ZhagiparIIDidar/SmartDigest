<script setup>
import { ref } from 'vue'
import TelegramConnect from '../components/TelegramConnect.vue'

import { useSessionStore } from '../stores/session.js'
import { storeToRefs } from 'pinia'
const session = useSessionStore()
const { api } = session
const { user } = storeToRefs(session)
const key = 'day-news:interval:' + user.value.id
const minutes = ref(Number(localStorage.getItem(key)) || null)
const busy = ref(false)
const error = ref('')
const saved = ref(false)

async function save() {
  busy.value = true
  saved.value = false
  error.value = ''
  try {
    const result = await api.interval(minutes.value)
    minutes.value = result.minutes
    localStorage.setItem(key, String(result.minutes))
    saved.value = true
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="narrow">
    <h1>Настройки</h1>
    <p>Вы вошли как <strong>{{ user.username }}</strong></p>
    <form @submit.prevent="save">
      <fieldset :disabled="busy" @change="saved = false">
        <legend>Как часто обновлять дайджест?</legend>
        <label v-for="option in [15, 60, 180]" :key="option" class="row">
          {{ option === 15 ? 'Каждые 15 минут' : option === 60 ? 'Каждый час' : 'Каждые 3 часа' }}
          <input v-model="minutes" type="radio" name="interval" :value="option" required>
        </label>
      </fieldset>
      <p v-if="error" role="alert">{{ error }}</p>
      <p v-if="saved" role="status">Частота обновления сохранена.</p>
      <button class="primary" :disabled="busy || !minutes">{{ busy ? 'Сохраняем…' : 'Сохранить' }}</button>
    </form>
    <RouterLink to="/chats">Изменить подписки</RouterLink>
    <TelegramConnect />
  </section>
</template>
