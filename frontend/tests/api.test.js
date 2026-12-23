import test from 'node:test'
import assert from 'node:assert/strict'
import { createApi } from '../services/api.js'

test('вход без токена, затем защищённый запрос с Bearer', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => Response.json({}))
  const api = createApi(() => 'test-token', () => {})
  await api.login('user@example.com', 'password')
  await api.me()
  const [login, me] = fetch.mock.calls.map(call => call.arguments)
  assert.equal(login[0], 'http://127.0.0.1:8000/auth/login')
  assert.equal(login[1].headers.Authorization, undefined)
  assert.deepEqual(JSON.parse(login[1].body), { login: 'user@example.com', password: 'password' })
  assert.equal(me[1].headers.Authorization, 'Bearer test-token')
})

test('401 завершает сеанс, 422 показывает причину ошибки', async t => {
  const expire = t.mock.fn()
  const api = createApi(() => 'token', expire)
  t.mock.method(globalThis, 'fetch', async () => Response.json({}, { status: 401 }))
  await assert.rejects(api.digest(), { status: 401 })
  assert.equal(expire.mock.callCount(), 1)
  globalThis.fetch.mock.mockImplementation(async () =>
    Response.json({ detail: [{ msg: 'Ошибка даты' }] }, { status: 422 }))
  await assert.rejects(api.register({}), /Ошибка даты/)
  assert.equal(expire.mock.callCount(), 1)
})

test('refresh token обновляет access token и повторяет исходный запрос', async t => {
  let calls = 0
  const setTokens = t.mock.fn()
  const api = createApi(() => 'old-token', () => {}, () => 'refresh-token', setTokens)
  t.mock.method(globalThis, 'fetch', async (url) => {
    calls += 1
    if (url.endsWith('/auth/refresh')) {
      return Response.json({ access_token: 'new-token', refresh_token: 'new-refresh' })
    }
    if (calls === 1) return Response.json({ detail: 'expired' }, { status: 401 })
    return Response.json({ username: 'student' })
  })

  const result = await api.me()

  assert.equal(result.username, 'student')
  assert.equal(setTokens.mock.callCount(), 1)
  assert.equal(setTokens.mock.calls[0].arguments[0].access_token, 'new-token')
})

test('подписки, обновление и частота используют методы из контракта', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => Response.json({}))
  const api = createApi(() => 'token', () => {})
  await api.subscribe(7, true)
  await api.subscribe(7, false)
  await api.refresh()
  await api.interval(180)
  const requests = fetch.mock.calls.map(({ arguments: [url, options] }) =>
    [options.method, new URL(url).pathname, options.body])
  assert.deepEqual(requests, [
    ['POST', '/subscriptions/7', undefined],
    ['DELETE', '/subscriptions/7', undefined],
    ['POST', '/digest/refresh', undefined],
    ['PUT', '/settings/refresh-interval', '{"minutes":180}'],
  ])
})
