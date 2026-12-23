import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { createApi } from '../services/api.js'

export const useSessionStore = defineStore('session', () => {
  const accessToken = ref(localStorage.getItem('access_token'))
  const refreshToken = ref(localStorage.getItem('refresh_token'))
  const user = ref(null)
  const sessionError = ref('')
  const notice = ref('')

  function clearSession() {
    accessToken.value = null
    refreshToken.value = null
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  function saveTokens(result) {
    accessToken.value = result.access_token
    refreshToken.value = result.refresh_token
    localStorage.setItem('access_token', accessToken.value)
    localStorage.setItem('refresh_token', refreshToken.value)
  }

  const api = createApi(
    () => accessToken.value,
    () => {
      if (accessToken.value) notice.value = 'Сеанс завершён. Войдите снова.'
      clearSession()
    },
    () => refreshToken.value,
    saveTokens,
  )

  async function login(loginName, password) {
    const result = await api.login(loginName, password)
    if (!result.access_token) throw new Error('Сервер не вернул токен доступа.')
    saveTokens(result)
    notice.value = ''
  }

  function logout() {
    clearSession()
  }

  return {
    accessToken: computed(() => accessToken.value),
    refreshToken: computed(() => refreshToken.value),
    user,
    sessionError,
    notice,
    api,
    login,
    logout,
  }
})
