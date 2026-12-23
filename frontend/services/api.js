import { createHttp } from './http.js'

export function createApi(getToken, onExpired, getRefreshToken = () => null, setTokens = () => {}, getSessionId = () => 0) {
  const http = createHttp({ getToken, onExpired, getRefreshToken, setTokens, getSessionId })
  const ai = { timeout: 40000 }

  return {
    register: data => http.post('/auth/register', data),
    login: (login, password) => http.post('/auth/login', { login, password }),
    refreshToken: token => http.post('/auth/refresh', { refresh_token: token }),
    logout: token => http.post('/auth/logout', { refresh_token: token }),
    me: () => http.get('/auth/me'),
    interval: minutes => http.put('/settings/refresh-interval', { minutes }),

    sourcesStatus: () => http.get('/sources/status'),
    chats: (page = 1, page_size = 20, refresh = false) =>
      http.get('/chats', { params: { page, page_size, refresh }, timeout: 60000 }),
    subscribe: (id, enabled) => enabled ? http.post('/subscriptions/' + id) : http.delete('/subscriptions/' + id),

    digest: (page = 1, page_size = 20) => http.get('/digest', { params: { page, page_size } }),
    ask: (question, previous) => http.post('/digest/ask', { question, previous }, ai),
    summary: (create = false) => create ? http.post('/digest/summary', null, ai) : http.get('/digest/summary'),
    refresh: () => http.post('/digest/refresh', null, { timeout: 150000 }),

    tasks: () => http.get('/tasks'),
    editTask: (id, data) => http.put('/tasks/' + id, data),

    telegramStatus: () => http.get('/telegram/auth/status'),
    telegramRequestCode: phone => http.post('/telegram/auth/request-code', { phone }),
    telegramConfirmCode: (phone, code) => http.post('/telegram/auth/confirm-code', { phone, code }),
    telegramConfirmPassword: password => http.post('/telegram/auth/confirm-password', { password }),
  }
}
