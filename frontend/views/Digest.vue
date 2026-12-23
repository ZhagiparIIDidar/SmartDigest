<script setup>
import { usePagination } from '../composables/usePagination.js'
import { computed, onMounted, ref } from 'vue'
import { RefreshCw, Inbox, Plus, X } from 'lucide-vue-next'
import Assistant from '../components/Assistant.vue'
import AISummary from '../components/AISummary.vue'
import Message from '../components/Message.vue'

import { useSessionStore } from '../stores/session.js'
const session = useSessionStore()
const { api } = session
const digest = ref(null)
const busy = ref(false)
const error = ref('')
const info = ref('')
const filter = ref('')
const { page, pageSize, hasNext, total, updatePage } = usePagination()
const categoryDialog = ref(false)
const categoryName = ref('')
const customCategories = ref(JSON.parse(localStorage.getItem('day-news-custom-categories') || '[]'))
const labels = {
  tasks: 'Задачи', study: 'Учёба', university_events: 'События вуза',
  family: 'Семья', news: 'Новости', cooking: 'Кулинария', work: 'Работа', clients: 'Клиенты',
}
const groups = computed(() => Object.entries(digest.value?.categories || {}).filter(([, messages]) => messages.length))
const visibleGroups = computed(() => customCategories.value.some(item => item.key === filter.value)
  ? groups.value
  : groups.value.filter(([key]) => !filter.value || key === filter.value))
function addCategory() {
  const name = categoryName.value.trim()
  if (!name) return
  const item = { key: `custom:${Date.now()}`, name }
  customCategories.value.push(item)
  localStorage.setItem('day-news-custom-categories', JSON.stringify(customCategories.value))
  filter.value = item.key
  categoryName.value = ''
  categoryDialog.value = false
}

async function load(refresh = false) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  info.value = ''
  try {
    if (refresh) {
      const result = await api.refresh()
      digest.value = result.digest
      info.value = 'Загружено сообщений: ' + result.imported
    } else {
      digest.value = await api.digest(page.value, pageSize)
    }
    updatePage(digest.value)
    if (!groups.value.some(([key]) => key === filter.value) && !customCategories.value.some(item => item.key === filter.value)) filter.value = ''
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

function goToPage(nextPage) {
  page.value = nextPage
  load()
}

onMounted(() => load())
</script>

<template>
  <div class="digest">
    <div class="heading">
      <h1>Дайджест</h1>
      <Assistant v-if="total" :digest="digest" />
      <button class="primary" :disabled="busy" @click="load(true)">
        <RefreshCw :class="{ spin: busy }" /> {{ busy ? 'Загрузка…' : 'Обновить' }}
      </button>
    </div>
    <p v-if="error" role="alert">{{ error }} <button v-if="!digest" @click="load()">Повторить</button></p>
    <p v-if="info" role="status">{{ info }}</p>
    <template v-if="digest">
      <AISummary v-if="total" :digest="digest" />
      <section v-if="groups.length">
        <h2>По категориям</h2>
        <div class="filters">
          <button :aria-pressed="!filter" @click="filter = ''">Все</button>
          <button v-for="[key] in groups" :key="key" :aria-pressed="filter === key" @click="filter = key">
            {{ labels[key] || key }}
          </button>
          <button type="button" @click="categoryDialog = true"><Plus :size="16" /> Добавить категорию</button>
          <button v-for="item in customCategories" :key="item.key" :aria-pressed="filter === item.key" @click="filter = item.key">{{ item.name }}</button>
        </div>
        <p v-if="customCategories.some(item => item.key === filter)" class="category-hint">Новая категория пока не имеет собственной логики и показывает все сообщения.</p>
        <div v-for="[key, messages] in visibleGroups" :key="key" class="group">
          <h3>{{ labels[key] || key }}</h3>
          <div><Message v-for="item in messages" :key="item.id" :message="item" /></div>
        </div>
      </section>
      <section v-if="!groups.length && !digest.top.length" class="empty">
        <Inbox :size="42" />
        <h2>Пока нет сообщений</h2>
        <p>Выберите чаты и нажмите «Обновить», чтобы собрать дайджест.</p>
        <RouterLink to="/chats">Выбрать чаты</RouterLink>
      </section>
      <div v-if="total" class="pagination digest-pagination">
        <button :disabled="page === 1 || busy" @click="goToPage(page - 1)">Назад</button>
        <span>Страница {{ page }} · {{ total }} сообщений</span>
        <button :disabled="!hasNext || busy" @click="goToPage(page + 1)">Вперёд</button>
      </div>
    </template>
    <div v-if="categoryDialog" class="modal-backdrop" @click.self="categoryDialog = false">
      <form class="modal" @submit.prevent="addCategory">
        <button type="button" class="modal-close" aria-label="Закрыть" @click="categoryDialog = false"><X /></button>
        <h2>Новая категория</h2>
        <p>Добавьте название категории. Пока она будет показывать все сообщения.</p>
        <label>Название<input v-model="categoryName" autofocus placeholder="Например, Проекты" /></label>
        <button class="primary">Добавить категорию</button>
      </form>
    </div>
  </div>
</template>
