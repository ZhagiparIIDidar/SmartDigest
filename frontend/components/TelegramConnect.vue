<script setup>
import { onMounted, ref } from 'vue'

import { useSessionStore } from '../stores/session.js'
const session = useSessionStore()
const { api } = session
const phone = ref('')
const code = ref('')
const password = ref('')
const step = ref('phone')
const busy = ref(false)
const authorized = ref(false)
const error = ref('')
const info = ref('')

async function checkStatus() {
  try { authorized.value = (await api.telegramStatus()).authorized } catch (err) { error.value = err.message }
}

async function requestCode() {
  busy.value = true; error.value = ''; info.value = ''
  try { await api.telegramRequestCode(phone.value); step.value = 'code'; info.value = 'Код отправлен в Telegram или SMS.' }
  catch (err) { error.value = err.message }
  finally { busy.value = false }
}

async function confirmCode() {
  busy.value = true; error.value = ''
  try {
    const result = await api.telegramConfirmCode(phone.value, code.value)
    if (result.requires_password) step.value = 'password'
    else { authorized.value = true; step.value = 'done' }
  } catch (err) { error.value = err.message }
  finally { busy.value = false }
}

async function confirmPassword() {
  busy.value = true; error.value = ''
  try { await api.telegramConfirmPassword(password.value); authorized.value = true; step.value = 'done' }
  catch (err) { error.value = err.message }
  finally { busy.value = false }
}

onMounted(checkStatus)
</script>

<template>
  <section class="telegram-connect source-panel">
    <div class="source-panel-heading">
      <div>
        <small class="eyebrow">ИСТОЧНИК СООБЩЕНИЙ</small>
        <h2>Подключение Telegram</h2>
      </div>
      <span class="source-badge">Telegram</span>
    </div>
    <p v-if="authorized" role="status">Telegram подключён. Группы будут доступны в разделе «Чаты».</p>
    <template v-else>
      <p>Введите номер телефона Telegram. Код придёт в приложение Telegram или по SMS.</p>
      <form v-if="step === 'phone'" @submit.prevent="requestCode">
        <label>Номер телефона<input v-model.trim="phone" type="tel" placeholder="+7 700 000 00 00" required></label>
        <button class="primary" :disabled="busy">{{ busy ? 'Отправляем…' : 'Получить код' }}</button>
      </form>
      <form v-else-if="step === 'code'" @submit.prevent="confirmCode">
        <label>Код из Telegram<input v-model.trim="code" inputmode="numeric" autocomplete="one-time-code" required></label>
        <button class="primary" :disabled="busy">{{ busy ? 'Проверяем…' : 'Подтвердить код' }}</button>
      </form>
      <form v-else-if="step === 'password'" @submit.prevent="confirmPassword">
        <label>Пароль двухэтапной защиты<input v-model="password" type="password" required></label>
        <button class="primary" :disabled="busy">{{ busy ? 'Проверяем…' : 'Подтвердить пароль' }}</button>
      </form>
    </template>
    <p v-if="info" role="status">{{ info }}</p>
    <p v-if="error" role="alert">{{ error }}</p>
  </section>
</template>
