import { ref, computed, watch } from 'vue'
import { defineStore } from 'pinia'
import { useSessionStore } from './session.js'

export const useTasksStore = defineStore('tasks', () => {
  const session = useSessionStore()
  const { api } = session
  watch(() => session.authenticated, active => {
    if (!active) reset()
  }, { flush: 'sync' })
  const tasks = ref([]), busy = ref(false), error = ref(''), tab = ref(0), order = ref('date')
  const priority = { high:0, medium:1, low:2 }
  let generation = 0
  const group = t => t.hidden ? 2 : t.done ? 1 : 0
  const count = n => tasks.value.filter(t => group(t) === n).length
  const byDate = (a,b) => (a.due || '9999-12-31').localeCompare(b.due || '9999-12-31')
  const byRank = (a,b) => priority[a.importance] - priority[b.importance]
  const shown = computed(() => tasks.value.filter(t => group(t) === tab.value)
    .sort((a,b) => order.value === 'date' ? byDate(a,b) || byRank(a,b) : byRank(a,b) || byDate(a,b)))

  function reset() {
    generation++
    tasks.value = []
    busy.value = false
    error.value = ''
    tab.value = 0
    order.value = 'date'
  }

  async function run(t, change) {
    if (busy.value) return
    const current = generation
    busy.value = true
    error.value = ''
    try {
      if (t) {
        await api.editTask(t.id, change)
        if (current === generation) Object.assign(t, change)
      } else {
        const rows = await api.tasks()
        if (current === generation) tasks.value = rows
      }
    } catch (e) {
      if (current === generation) error.value = e.message
    } finally {
      if (current === generation) busy.value = false
    }
  }

  return { tasks, busy, error, tab, order, shown, count, reset, run }
})
