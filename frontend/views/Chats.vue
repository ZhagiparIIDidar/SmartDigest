<script setup>
import { usePagination } from '../composables/usePagination.js'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, MessagesSquare } from 'lucide-vue-next'

import { useSessionStore } from '../stores/session.js'
import { storeToRefs } from 'pinia'
const session = useSessionStore()
const { api } = session
const { user } = storeToRefs(session)
const router = useRouter()
const chats = ref([])
const { page, pageSize, hasNext, total, updatePage } = usePagination()
const selected = ref([])
const loading = ref(true)
const saving = ref(false)
const error = ref('')
const sourceConfigured = ref(true)
const sourceConnected = ref(true)
const apiBase = (import.meta.env?.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

function avatarUrl(chat) {
  return chat.avatar_url ? apiBase + chat.avatar_url : ''
}

const saved = ref(new Set())

async function load(targetPage = 1) {
  error.value = ''
  loading.value = true
  try {
    const source = await api.sourcesStatus()
    sourceConfigured.value = source.configured
    sourceConnected.value = source.connected
    if (!source.configured || !source.connected) {
      chats.value = []
      total.value = 0
      return
    }
    const result = await api.chats(targetPage, pageSize)
    chats.value = result.items
    updatePage(result)
    selected.value = chats.value.filter(chat => chat.subscribed).map(chat => chat.id)
    saved.value = new Set(selected.value)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function previousPage() { if (page.value > 1) load(page.value - 1) }
function nextPage() { if (hasNext.value) load(page.value + 1) }

async function save() {
  if (saving.value) return
  saving.value = true
  error.value = ''
  try {
    for (const chat of chats.value) {
      const enabled = selected.value.includes(chat.id)
      if (enabled === saved.value.has(chat.id)) continue
      const result = await api.subscribe(chat.id, enabled)
      if (result.subscribed) saved.value.add(chat.id)
      else saved.value.delete(chat.id)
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
    <form v-else-if="chats.length" class="chats-form" @submit.prevent="save">
      <button class="primary save-top" :disabled="saving">
        {{ saving ? 'Сохраняем…' : 'Сохранить и открыть дайджест' }} <ArrowRight />
      </button>
      <label v-for="chat in chats" :key="chat.id" class="row">
        <img v-if="avatarUrl(chat)" class="chat-avatar" :src="avatarUrl(chat)" :alt="''" @error="$event.currentTarget.style.display = 'none'">
        <MessagesSquare v-else />
        <span class="chat-name">
          <strong>{{ chat.name }}</strong>
          <small>{{ chat.source }}</small>
        </span>
        <input v-model="selected" type="checkbox" :value="chat.id" :disabled="saving">
      </label>
      <div class="pagination">
        <button type="button" :disabled="page === 1 || loading" @click="previousPage">Назад</button>
        <span>Страница {{ page }} · {{ total }} групп</span>
        <button type="button" :disabled="!hasNext || loading" @click="nextPage">Вперёд</button>
      </div>
    </form>
    <div v-else>
      <div v-if="!error && (!sourceConfigured || !sourceConnected)" class="source-empty">
        <MessagesSquare :size="42" />
        <h2>Источник не подключён</h2>
        <p>Подключите Telegram, чтобы получить доступ к своим группам и чатам.</p>
        <RouterLink class="primary source-link" to="/settings">Подключить источник</RouterLink>
      </div>
      <p v-else-if="!error">Доступных групповых чатов пока нет.</p>
      <button v-if="error || (sourceConfigured && sourceConnected)" class="primary" @click="load">Повторить</button>
    </div>
    <small>Подписки сохраняются на сервере. Список групп кэшируется, чтобы переходы между страницами не запускали новую загрузку.</small>
  </section>
</template>
