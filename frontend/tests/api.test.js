import test from 'node:test'
import assert from 'node:assert/strict'
import axios from 'axios'
import { createApi } from '../services/api.js'

function mockServer(t, handle) {
  const original = axios.defaults.adapter
  t.after(() => { axios.defaults.adapter = original })
  const requests = []
  axios.defaults.adapter = async config => {
    requests.push(config)
    const [status, data = {}] = await handle(config)
    const response = { config, status, data }
    if (status >= 400) throw new axios.AxiosError('HTTP', null, config, null, response)
    return response
  }
  return requests
}

test('вход без токена, профиль с Bearer', async t => {
  const calls = mockServer(t, () => [200])
  const api = createApi(() => 'demo', () => {})
  await api.login('student', 'pw')
  await api.me()
  assert.equal(calls[0].headers.Authorization, undefined)
  assert.deepEqual(JSON.parse(calls[0].data), { login:'student', password:'pw' })
  assert.equal(calls[1].headers.Authorization, 'Bearer demo')
})

test('401 завершает сеанс, 422 показывает причину ошибки', async t => {
  mockServer(t, c => c.url === '/auth/register' ? [422,{detail:[{msg:'Ошибка даты'}]}] : [401])
  const expire = t.mock.fn()
  const api = createApi(() => 'token', expire)
  await assert.rejects(api.digest(), { status:401 })
  await assert.rejects(api.register({}), /Ошибка даты/)
  assert.equal(expire.mock.callCount(), 1)
})

test('два запроса с истёкшим токеном используют одно обновление', async t => {
  let token = 'old'
  const calls = mockServer(t, c => {
    if (c.url === '/auth/refresh') return [200,{access_token:'new'}]
    return c.headers.Authorization === 'Bearer new' ? [200,{ok:true}] : [401]
  })
  const api = createApi(() => token, assert.fail, () => 'refresh', r => { token = r.access_token })
  const results = await Promise.all([api.me(),api.tasks()])
  assert.ok(results.every(r => r.ok))
  assert.equal(calls.filter(c => c.url === '/auth/refresh').length,1)
  assert.equal(calls.length,5)
})

test('подписки, импорт и настройки используют методы API', async t => {
  const calls = mockServer(t, () => [200])
  const api = createApi(() => 'demo', assert.fail)
  await api.subscribe(7,true)
  await api.subscribe(7,false)
  await api.refresh()
  await api.interval(180)
  assert.deepEqual(calls.map(c => [c.method,c.url]), [
    ['post','/subscriptions/7'],['delete','/subscriptions/7'],
    ['post','/digest/refresh'],['put','/settings/refresh-interval']
  ])
  assert.deepEqual(JSON.parse(calls[3].data),{minutes:180})
})

test('ошибка обновления не вызывает бесконечных повторов', async t => {
  const calls = mockServer(t, () => [401])
  const expire = t.mock.fn()
  const api = createApi(() => 'old',expire,() => 'refresh')
  await assert.rejects(api.tasks(), {status:401})
  assert.equal(calls.length,2)
  assert.equal(expire.mock.callCount(),1)
})

test('тайм-аут ассистента показывает понятную ошибку', async t => {
  const calls = mockServer(t, c => { throw new axios.AxiosError('timeout','ECONNABORTED',c) })
  await assert.rejects(createApi(() => null,assert.fail).ask('Когда экзамен?',''),/долго/)
  assert.equal(calls[0].timeout,40000)
})

test('ответ обновления после выхода не возвращает пользователя в аккаунт', async t => {
  let session = 1
  mockServer(t, c => {
    if (c.url !== '/auth/refresh') return [401]
    session++
    return [200,{access_token:'late'}]
  })
  const api = createApi(() => 'old',assert.fail,() => 'refresh',assert.fail,() => session)
  await assert.rejects(api.me(),/Сеанс изменился/)
})
