<script setup>
import { ref } from 'vue'
import { useSessionStore } from '../stores/session.js'
const session = useSessionStore()
const { api } = session
const saved = ref(false), saving = ref(false), error = ref('')
async function add(id) {
  saving.value = true
  error.value = ''
  try {
    await api.editTask(id, { hidden:false })
    saved.value = true
  } catch (err) { error.value = err.message }
  finally { saving.value = false }
}
defineProps({ message: { type: Object, required: true } })
const importance = { high: 'Высокая', medium: 'Средняя', low: 'Низкая' }
const format = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
</script>

<template>
  <article>
    <div class="meta">
      <span><strong>{{ message.author }}</strong><small v-if="message.group_name" class="message-group"> · {{ message.group_name }}</small></span>
      <time :datetime="message.created_at">{{ format.format(new Date(message.created_at)) }}</time>
    </div>
    <p>{{ message.text }}</p>
    <p v-if="message.is_task"><strong>Задача</strong><span v-if="message.deadline_text"> · Срок — {{ message.deadline_text }}</span></p>
    <small :class="{ high: message.importance === 'high' }">{{ importance[message.importance] }} важность</small>
    <div style="margin-top:10px">
      <RouterLink v-if="saved" to="/tasks">Открыть задачи →</RouterLink>
      <button v-else :disabled="saving" @click="add(message.id)">＋ В мои задачи</button>
      <span v-if="error" role="alert">{{ error }}</span>
    </div>
  </article>
</template>
