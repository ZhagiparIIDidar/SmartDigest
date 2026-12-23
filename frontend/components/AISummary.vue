<script setup>
import { ref, watch } from 'vue'
import { Sparkles } from 'lucide-vue-next'
const props = defineProps({ digest: Object })
import { useSessionStore } from '../stores/session.js'
const session = useSessionStore()
const { api } = session
const data = ref(null), busy = ref(false), error = ref('')
let version = 0
async function load(create) {
  const current = ++version
  busy.value = true
  error.value = ''
  if (!create) data.value = null
  try {
    const result = await api.summary(create)
    if (version === current) data.value = result
  } catch (err) {
    if (version === current) error.value = err.message
  } finally {
    if (version === current) busy.value = false
  }
}
watch(() => props.digest, () => load(false), { immediate:true })
</script>

<template>
  <section class="brief" aria-live="polite">
    <div class="brief-head">
      <h2><Sparkles :size="21" /> Главное из чатов</h2>
      <small v-if="data">{{ data.mode === 'gemini' ? 'Gemini · ' : '' }}Последние сообщения · {{ data.count }}</small>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="data?.mode === 'local'">Gemini недоступен. Показаны выдержки из важных сообщений.</p>
    <p v-if="data?.mode === 'gemini' && !data.items.length">Важных событий не найдено.</p>
    <details v-for="item in data?.items" :key="item.id">
      <summary>{{ item.text }}</summary>
      <blockquote><b>{{ item.group }} · {{ item.date.slice(0,10) }}</b><br>{{ item.source }}</blockquote>
    </details>
    <template v-if="data && data.mode !== 'gemini'">
      <p>Для сводки в Google Gemini уйдут тексты из всех подписок, до 60 последних сообщений по 800 символов. Сводка сохранится в вашем профиле.</p>
      <button class="primary" :disabled="busy" @click="load(true)">{{ busy ? 'Собираем сводку…' : 'Создать сводку с Gemini' }}</button>
    </template>
    <button v-else-if="error" @click="load(false)">Повторить</button>
  </section>
</template>

<style scoped>
.brief{border:1px solid #171717;border-radius:16px;padding:clamp(16px,3vw,28px);margin:24px 0;overflow-wrap:anywhere}
.brief-head,.brief h2{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0}
.brief-head{justify-content:space-between;margin-bottom:16px}
.brief small,.brief p{color:#555;font-size:14px;line-height:1.5}
details{border-top:1px solid #ddd;padding:14px 0}
summary{cursor:pointer;font-weight:600;line-height:1.5}
blockquote{margin:12px 0 0;padding:14px;background:#f5f5f5;border-radius:8px;white-space:pre-wrap}
</style>
