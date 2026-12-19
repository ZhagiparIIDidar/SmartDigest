<script setup>
import { inject, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, MessagesSquare } from 'lucide-vue-next'

const { api, user } = inject('session')
const router = useRouter()
const chats = ref([])
const selected = ref([])
const loading = ref(true)
const saving = ref(false)
const error = ref('')

const key = 'day-news:chats:' + user.value.id
const saved = new Set(JSON.parse(localStorage.getItem(key) || '[]'))

async function load() {
  error.value = ''
  loading.value = true
  try {
    chats.value = await api.chats()
    selected.value = chats.value.filter(chat => saved.has(chat.id)).map(chat => chat.id)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function save() {
  if (saving.value) return
  saving.value = true
  error.value = ''
  try {
    for (const chat of chats.value) {
      const enabled = selected.value.includes(chat.id)
      if (enabled === saved.has(chat.id)) continue
      const result = await api.subscribe(chat.id, enabled)
      if (result.subscribed) saved.add(chat.id)
      else saved.delete(chat.id)
      localStorage.setItem(key, JSON.stringify([...saved]))
    }
    await router.push('/digest')
  } catch (err) {
    error.value = err.message
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <section class="narrow">
    <h1>Мои чаты</h1>
    <p>Выберите группы для дайджеста. Чтобы отписаться, снимите галочку и сохраните выбор.</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="loading" role="status">Загружаем чаты…</p>
    <form v-else-if="chats.length" @submit.prevent="save">
      <label v-for="chat in chats" :key="chat.id" class="row">
        <MessagesSquare /> {{ chat.name }}
        <input v-model="selected" type="checkbox" :value="chat.id" :disabled="saving">
      </label>
      <button class="primary" :disabled="saving">{{ saving ? 'Сохраняем…' : 'Сохранить и открыть дайджест' }} <ArrowRight /></button>
    </form>
    <div v-else>
      <p v-if="!error">Доступных групповых чатов пока нет.</p>
      <button class="primary" @click="load">Повторить</button>
    </div>
    <small>Отметки подписок сохраняются в этом браузере.</small>
  </section>
</template>
