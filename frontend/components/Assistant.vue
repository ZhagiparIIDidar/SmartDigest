<script setup>
import { ref, watch, nextTick } from 'vue'
import { Sparkles, X, ArrowUp } from 'lucide-vue-next'
const props = defineProps(['digest'])
import { useSessionStore } from '../stores/session.js'
const session = useSessionStore()
const { api } = session
const dialog = ref(), input = ref(), feed = ref()
const turns = ref([]), question = ref(''), busy = ref(false)
const examples = ['Когда и где защита проекта?', 'Как распределяются баллы?', 'Какие ближайшие дедлайны?']
let version = 0
function clear() {
  version++
  turns.value = []
  question.value = ''
  busy.value = false
}
watch(() => props.digest, clear)
async function scroll() {
  await nextTick()
  if (feed.value) feed.value.scrollTop = feed.value.scrollHeight
}
async function send() {
  const q = question.value.trim()
  if (!q || busy.value) return
  const current = ++version
  const previous = turns.value.at(-1)?.question || ''
  turns.value.push({ question:q })
  question.value = ''
  busy.value = true
  scroll()
  try {
    const response = await api.ask(q,previous)
    if (version === current) turns.value.at(-1).response = response
  } catch {
    if (version === current) turns.value.at(-1).error = true
  } finally {
    if (version === current) {
      busy.value = false
      await scroll()
      input.value?.focus()
    }
  }
}
</script>
<template>
  <button class="ask" @click="dialog.showModal(); input.focus()"><Sparkles :size="19"/> Спросить ИИ</button>
  <dialog ref="dialog" aria-label="Вопросы по чатам">
    <div class="panel">
      <div class="toolbar"><Sparkles/><h2>Спросить ИИ</h2>
        <button v-if="turns.length" :disabled="busy" @click="clear">Очистить</button>
        <button aria-label="Закрыть" @click="dialog.close()"><X/></button>
      </div>
      <div class="feed" ref="feed" aria-live="polite">
        <template v-if="!turns.length">
          <h3>Что найти в переписке?</h3>
          <p>Поиск по 100 последним сообщениям из ваших подписок. Выберите пример или напишите свой вопрос.</p>
          <button v-for="q in examples" :key="q" class="example" @click="question=q; input.focus()">{{ q }}</button>
        </template>
        <div v-for="(turn,i) in turns" :key="i">
          <div class="bubble">{{ turn.question }}</div>
          <p v-if="turn.error">Не удалось получить ответ. Проверьте соединение с сервером.</p>
          <template v-else-if="turn.response">
            <small>{{ turn.response.mode === 'local' ? 'Gemini недоступен · Поиск по словам' : turn.response.mode === 'empty' ? 'Нет сообщений' : 'Gemini' }} · Проверено сообщений — {{ turn.response.searched }}</small>
            <p v-if="!turn.response.items.length">В выбранных сообщениях ответа не нашлось.</p>
            <div v-for="(point,j) in turn.response.items" :key="j" class="point">
              {{ point.text }}
              <details><summary>Источник · {{ point.group }} · {{ point.date.slice(0,10) }}</summary>{{ point.source }}</details>
            </div>
          </template>
          <p v-else>Ищу ответ в сообщениях…</p>
        </div>
      </div>
      <form @submit.prevent="send">
        <small>В Google Gemini отправятся текущий и предыдущий вопросы и до 30 фрагментов переписки по 1 000 символов.</small>
        <div class="compose">
          <input ref="input" v-model="question" maxlength="500" aria-label="Вопрос" placeholder="Задайте вопрос…" />
          <button class="primary" aria-label="Отправить" :disabled="busy || !question.trim()"><ArrowUp/></button>
        </div>
      </form>
    </div>
  </dialog>
</template>
<style scoped>
.ask,.toolbar,.compose{display:flex;align-items:center;gap:10px}
.ask{margin-left:auto;min-height:50px;font-weight:600}
dialog{margin:0 0 0 auto;width:min(510px,100vw);max-width:100%;height:100dvh;max-height:100dvh;border:0;padding:0;color:#161616}
dialog::backdrop{background:#0005}
.panel{display:grid;grid-template-rows:auto 1fr auto;height:100%;text-align:left}
.toolbar,.feed,form{padding:20px}
.toolbar{border-bottom:1px solid #ddd}
.toolbar h2{font-size:22px;flex:1}
.toolbar button{border:none;padding:5px;font-size:14px}
.feed{overflow:auto;overflow-wrap:anywhere;min-height:0}
h3{margin:32px 0 12px;font-size:26px}
p{margin:10px 0 20px}
.example{display:block;margin-top:10px;text-align:left}
.bubble{background:#171717;color:white;border-radius:16px 16px 2px 16px;padding:12px 16px;width:fit-content;max-width:90%;margin:22px 0 18px auto}
.point{margin:14px 0}
details{white-space:pre-wrap;font-size:14px;color:#444;background:#f5f5f5;border-radius:8px;margin-top:6px;padding:10px}
summary{cursor:pointer;font-weight:600}
form{display:block;border-top:1px solid #ddd}
form small{font-size:12px;display:block;margin-bottom:12px}
.compose input{flex:1;min-width:0;border:1px solid #999;border-radius:8px;padding:12px}
.compose button{padding:12px}
</style>
