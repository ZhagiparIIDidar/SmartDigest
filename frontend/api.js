const baseUrl = (import.meta.env?.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

export function createApi(getToken, onExpired) {
  async function request(path, method = 'GET', data) {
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
      if (token === getToken()) onExpired()
      message = path === '/auth/login' ? 'Проверьте логин и пароль.' : 'Войдите снова.'
    }
    if (typeof message !== 'string') message = 'Ошибка сервера (' + response.status + ')'
    throw Object.assign(new Error(message), { status: response.status })
  }

  return {
    register: data => request('/auth/register', 'POST', data),
    login: (login, password) => request('/auth/login', 'POST', { login, password }),
    me: () => request('/auth/me'),
    chats: () => request('/chats'),
    subscribe: (id, enabled) => request('/subscriptions/' + id, enabled ? 'POST' : 'DELETE'),
    digest: () => request('/digest'),
    refresh: () => request('/digest/refresh', 'POST'),
    interval: minutes => request('/settings/refresh-interval', 'PUT', { minutes }),
  }
}
