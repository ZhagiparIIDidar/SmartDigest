import axios from 'axios'

const baseURL = import.meta.env?.VITE_API_URL || 'http://127.0.0.1:8000'
const publicRoutes = ['/auth/login', '/auth/register', '/auth/refresh']

function readableError(error) {
  const status = error.response?.status
  let message = error.response?.data?.detail
  if (Array.isArray(message)) message = message.map(item => item.msg).join(' • ')
  if (status === 401) {
    message = error.config.url === '/auth/login' ? 'Проверьте логин и пароль.' : 'Войдите снова.'
  } else if (!status) {
    message = ['ECONNABORTED', 'ETIMEDOUT'].includes(error.code)
      ? 'Сервер долго не отвечает. Попробуйте ещё раз.'
      : 'Сервер недоступен. Проверьте подключение.'
  }
  return Object.assign(new Error(typeof message === 'string' ? message : 'Ошибка сервера (' + status + ')'), { status })
}

export function createHttp({ getToken, getRefreshToken, setTokens, onExpired, getSessionId }) {
  const http = axios.create({ baseURL, timeout: 15000 })
  let pending = null

  // 1. Add the current access token to every protected request.
  http.interceptors.request.use(config => {
    config.sessionId ??= getSessionId()
    const token = getToken()
    if (token && !publicRoutes.includes(config.url)) {
      config.headers.set('Authorization', 'Bearer ' + token)
    }
    return config
  }, undefined, { synchronous: true })

  // 2. Exchange the refresh token for a new access/refresh pair.
  async function refreshAccessToken(sessionId) {
    const refresh = getRefreshToken()
    const result = await http.post('/auth/refresh', { refresh_token: refresh })
    if (sessionId !== getSessionId() || refresh !== getRefreshToken()) {
      throw new Error('Сеанс изменился.')
    }
    setTokens(result)
  }

  http.interceptors.response.use(response => response.data, async error => {
    const config = error.config
    if (error.response?.status !== 401 || !config || publicRoutes.includes(config.url)
        || config.sessionId !== getSessionId()) throw readableError(error)

    if (config.retried || !getRefreshToken()) {
      onExpired()
      throw readableError(error)
    }
    config.retried = true
    if (config.headers.get('Authorization') === 'Bearer ' + getToken()) {
      if (pending?.id !== config.sessionId) {
        const id = config.sessionId
        pending = { id, promise: refreshAccessToken(id).finally(() => {
          if (pending?.id === id) pending = null
        }) }
      }
      try {
        await pending.promise
      } catch (failure) {
        if (failure.status === 401 && config.sessionId === getSessionId()) onExpired()
        throw failure
      }
    }
    if (config.sessionId !== getSessionId()) throw new Error('Сеанс изменился.')
    return http.request(config)
  })
  return http
}
