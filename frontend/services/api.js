const baseUrl = (import.meta.env?.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

export function createApi(getToken, onExpired, getRefreshToken = () => null, setTokens = () => {}) {
  async function request(path, method = 'GET', data, allowRefresh = true) {
    const headers = {}
    const token = getToken()
    if (token && !['/auth/login', '/auth/register'].includes(path)) {
      headers.Authorization = 'Bearer ' + token
    }
    if (data) headers['Content-Type'] = 'application/json'

    let response
    try {
      response = await fetch(baseUrl + path, { method, headers, body: JSON.stringify(data) })
    } catch {
      throw new Error('Сервер недоступен. Проверьте подключение к API и повторите попытку.')
    }
    const result = await response.json().catch(() => null)
    if (response.ok) return result

    let message = result?.detail
    if (Array.isArray(message)) message = message.map(item => item.msg).join(' • ')
    if (response.status === 401) {
      const refreshToken = getRefreshToken()
      if (allowRefresh && refreshToken && path !== '/auth/refresh') {
        try {
          const refreshed = await request('/auth/refresh', 'POST', { refresh_token: refreshToken }, false)
          setTokens(refreshed)
          return request(path, method, data, false)
        } catch {
          // The refresh token is invalid; continue with normal session expiration.
        }
      }
      if (token === getToken()) onExpired()
      message = path === '/auth/login' ? 'Проверьте логин и пароль.' : 'Войдите снова.'
    }
    if (typeof message !== 'string') message = 'Ошибка сервера (' + response.status + ')'
    throw Object.assign(new Error(message), { status: response.status })
  }

  return {
    register: data => request('/auth/register', 'POST', data),
    login: (login, password) => request('/auth/login', 'POST', { login, password }),
    refreshToken: refreshToken => request('/auth/refresh', 'POST', { refresh_token: refreshToken }),
    logout: refreshToken => request('/auth/logout', 'POST', { refresh_token: refreshToken }),
    me: () => request('/auth/me'),
    sourcesStatus: () => request('/sources/status'),
    chats: (page = 1, pageSize = 20, refresh = false) =>
      request(`/chats?page=${page}&page_size=${pageSize}&refresh=${refresh}`),
    subscribe: (id, enabled) => request('/subscriptions/' + id, enabled ? 'POST' : 'DELETE'),
    digest: (page = 1, pageSize = 20) => request(`/digest?page=${page}&page_size=${pageSize}`),
    tasks: () => request('/tasks'),
    editTask: (id, data) => request('/tasks/' + id, 'PUT', data),
    ask: (question, previous) => request("/digest/ask", "POST", { question, previous }),
    summary: (create = false) => request('/digest/summary', create ? 'POST' : 'GET'),
    refresh: () => request('/digest/refresh', 'POST'),
    interval: minutes => request('/settings/refresh-interval', 'PUT', { minutes }),
    telegramStatus: () => request('/telegram/auth/status'),
    telegramRequestCode: phone => request('/telegram/auth/request-code', 'POST', { phone }),
    telegramConfirmCode: (phone, code) => request('/telegram/auth/confirm-code', 'POST', { phone, code }),
    telegramConfirmPassword: password => request('/telegram/auth/confirm-password', 'POST', { password }),
  }
}
