import { defineStore } from 'pinia'
import { markRaw, ref } from 'vue'
import { createApi } from '../services/api.js'

export const useSessionStore = defineStore('session', () => {
  const user = ref(null)
  const notice = ref('')
  const sessionError = ref('')
  const authenticated = ref(Boolean(localStorage.getItem('access_token')))
  let access = localStorage.getItem('access_token')
  let refresh = localStorage.getItem('refresh_token')
  let generation = 0

  function saveTokens(result) {
    if (!result.access_token) throw new Error('Сервер не вернул токен доступа.')
    access = result.access_token
    refresh = result.refresh_token || refresh
    localStorage.setItem('access_token', access)
    if (refresh) localStorage.setItem('refresh_token', refresh)
    authenticated.value = true
  }

  function logout() {
    generation++
    access = refresh = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    user.value = null
    sessionError.value = ''
    authenticated.value = false
  }

  const api = markRaw(createApi(() => access, () => {
    if (access) notice.value = 'Сеанс завершён. Войдите снова.'
    logout()
  }, () => refresh, saveTokens, () => generation))

  async function login(name, password) {
    const result = await api.login(name, password)
    generation++
    user.value = null
    refresh = null
    saveTokens(result)
    notice.value = sessionError.value = ''
  }

  async function loadUser() {
    if (user.value || !authenticated.value) return
    const current = generation
    try {
      const profile = await api.me()
      if (current === generation) {
        user.value = profile
        sessionError.value = ''
      }
    } catch (error) {
      if (current === generation && error.status !== 401) sessionError.value = error.message
      throw error
    }
  }

  return { api, authenticated, user, notice, sessionError, login, logout, loadUser }
})
