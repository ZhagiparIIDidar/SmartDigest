<script setup>
import { computed, inject, onMounted, ref } from 'vue'
import { RefreshCw, Inbox } from 'lucide-vue-next'
import Message from './Message.vue'

const { api } = inject('session')
const digest = ref(null)
const busy = ref(false)
const error = ref('')
const info = ref('')
const filter = ref('')
const labels = {
  tasks: 'Задачи', study: 'Учёба', university_events: 'События вуза',
  family: 'Семья', news: 'Новости', cooking: 'Кулинария', work: 'Работа', clients: 'Клиенты',
}
const groups = computed(() => Object.entries(digest.value?.categories || {}).filter(([, messages]) => messages.length))
const visibleGroups = computed(() => groups.value.filter(([key]) => !filter.value || key === filter.value))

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
      digest.value = await api.digest()
    }
    if (!groups.value.some(([key]) => key === filter.value)) filter.value = ''
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

onMounted(() => load())
</script>

<template>
  <div class="digest">
    <div class="heading">
      <h1>Дайджест</h1>
      <button class="primary" :disabled="busy" @click="load(true)">
        <RefreshCw :class="{ spin: busy }" /> {{ busy ? 'Загрузка…' : 'Обновить' }}
      </button>
    </div>
    <p v-if="error" role="alert">{{ error }} <button v-if="!digest" @click="load()">Повторить</button></p>
    <p v-if="info" role="status">{{ info }}</p>
    <template v-if="digest">
      <section v-if="digest.top.length">
        <h2>Главное</h2>
        <div class="cards">
          <Message v-for="item in digest.top" :key="item.id" :message="item" />
        </div>
      </section>
      <section v-if="groups.length">
        <h2>По категориям</h2>
        <div class="filters">
          <button :aria-pressed="!filter" @click="filter = ''">Все</button>
          <button v-for="[key] in groups" :key="key" :aria-pressed="filter === key" @click="filter = key">
            {{ labels[key] || key }}
          </button>
        </div>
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
    </template>
  </div>
</template>
