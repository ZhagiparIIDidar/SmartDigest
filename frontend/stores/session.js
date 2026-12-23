import { defineStore } from 'pinia'
import { markRaw, ref } from 'vue'
import { createApi } from '../services/api.js'

export const useSessionStore = defineStore('session', () => {
  const user = ref(null)
  const notice = ref('')
  const sessionError = ref('')
  const authenticated = ref(Boolean(localStorage.getItem('access_token')))
  const accessToken = ref(localStorage.getItem('access_token'))
  const refreshToken = ref(localStorage.getItem('refresh_token'))
  let sessionVersion = 0

  function saveTokens(result) {
    if (!result.access_token) throw new Error('Сервер не вернул токен доступа.')
    accessToken.value = result.access_token
    refreshToken.value = result.refresh_token || refreshToken.value
    localStorage.setItem('access_token', accessToken.value)
    if (refreshToken.value) localStorage.setItem('refresh_token', refreshToken.value)
    authenticated.value = true
  }

  function clearSession() {
    sessionVersion++
    accessToken.value = null
    refreshToken.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    user.value = null
    sessionError.value = ''
    authenticated.value = false
  }

  // The API client adds access token and refreshes it after a 401 response.
  const api = markRaw(createApi(
    () => accessToken.value,
    () => {
      if (accessToken.value) notice.value = 'Сеанс завершён. Войдите снова.'
      clearSession()
    },
    () => refreshToken.value,
    saveTokens,
    () => sessionVersion,
  ))

  async function login(name, password) {
    const result = await api.login(name, password)
    sessionVersion++
    user.value = null
    saveTokens(result)
    notice.value = sessionError.value = ''
  }

  async function register(data) {
    return api.register(data)
  }

  async function logout() {
    const token = refreshToken.value
    clearSession()
    if (token) {
      try {
        await api.logout(token)
      } catch {
        // The local session is already cleared even if the server is offline.
      }
    }
  }

  async function loadUser() {
    if (user.value || !authenticated.value) return
    const current = sessionVersion
    try {
      const profile = await api.me()
      if (current === sessionVersion) {
        user.value = profile
        sessionError.value = ''
      }
    } catch (error) {
      if (current === sessionVersion && error.status !== 401) sessionError.value = error.message
      throw error
    }
  }

  return {
    api, authenticated, user, notice, sessionError,
    accessToken, refreshToken, login, register, logout, loadUser,
  }
})
