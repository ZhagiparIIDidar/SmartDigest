<script setup>
import { onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { CalendarDays, Check, RefreshCw } from 'lucide-vue-next'
import { useTasksStore } from '../stores/tasks.js'
const store = useTasksStore()
const { busy, error, tab, order, shown } = storeToRefs(store)
const { run, count } = store
const names = ['В работе', 'Готово', 'Скрытые']
const priority = { high:0, medium:1, low:2 }
const labels = ['Высокая', 'Средняя', 'Низкая']
function overdue(t) {
  const d = new Date()
  return !t.done && t.due && new Date(t.due+'T00:00:00') < d.setHours(0,0,0,0)
}
onMounted(() => run())
</script>

<template>
  <div class="digest">
    <div class="heading">
      <h1>Мои задачи</h1>
      <button class="primary" :disabled="busy" @click="run()"><RefreshCw :class="{spin:busy}"/>Обновить</button>
    </div>
    <p>Задачи из ваших подписок. Уточните дату, если срок указан словами.</p>
    <div class="tools">
      <div class="filters">
        <button v-for="(name,i) in names" :key="name" :aria-pressed="tab===i" @click="tab=i">{{ name }} · {{ count(i) }}</button>
      </div>
      <select v-model="order" aria-label="Сортировка">
        <option value="date">По дате</option><option value="rank">По приоритету</option>
      </select>
    </div>
    <p role="alert" v-if="error">{{ error }}</p>
    <p v-if="!shown.length && !busy && !error">Здесь пока нет задач. <RouterLink to="/digest">Перейти в дайджест</RouterLink></p>
    <article v-for="t in shown" :key="t.id">
      <div class="meta">
        <strong>{{ t.group_name }} · {{ t.created_at.slice(0,10) }}</strong>
        <small :class="{high:t.importance==='high'}">{{ labels[priority[t.importance]] }} важность</small>
      </div>
      <div class="body" :class="{done:t.done}">{{ t.text }}</div>
      <p v-if="t.deadline_text">Срок из сообщения — {{ t.deadline_text }}</p>
      <div class="actions">
        <label><CalendarDays :size="18"/> {{ overdue(t) ? 'Просрочено' : 'Дата' }}
          <input type="date" :value="t.due || ''" :disabled="busy"
            @change="async e => { const el=e.target; await run(t,{due:el.value || null}); el.value=t.due || '' }"/>
        </label>
        <button :disabled="busy" @click="run(t,{hidden:!t.hidden})">{{ t.hidden ? 'Восстановить' : 'Скрыть' }}</button>
        <button v-if="!t.hidden" class="primary" :disabled="busy" @click="run(t,{done:!t.done})"><Check v-if="!t.done"/>{{ t.done ? 'Вернуть в работу' : 'Готово' }}</button>
      </div>
    </article>
  </div>
</template>

<style scoped>
.tools,.actions,label{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.tools{justify-content:space-between;margin:22px 0}
.filters{margin:0}
select,input{font:inherit;border:1px solid #aaa;border-radius:7px;padding:9px}
article{border:1px solid #222;border-radius:14px;padding:22px;margin-bottom:16px}
.body{white-space:pre-wrap;overflow-wrap:anywhere;margin:14px 0;line-height:1.55}
.done{text-decoration:line-through;color:#666}
.actions{margin-top:16px}
label{margin-right:auto}
.actions .primary{min-height:0;padding:9px 16px}
</style>
