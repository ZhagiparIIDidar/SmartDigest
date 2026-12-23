import { test, beforeEach } from 'node:test'
import assert from 'node:assert/strict'
import { createPinia, setActivePinia } from 'pinia'
import { useSessionStore } from '../stores/session.js'
import { useTasksStore } from '../stores/tasks.js'

beforeEach(() => {
  const storage = new Map()
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
    getItem: key => storage.get(key) ?? null,
    setItem: (key, value) => storage.set(key, value),
    removeItem: key => storage.delete(key)
  } })
  setActivePinia(createPinia())
})

async function signedIn() {
  const session = useSessionStore()
  session.api.login = async () => ({ access_token: 'demo', refresh_token: 'refresh' })
  await session.login('student', 'test')
  return session
}

test('login, profile, reload and logout', async () => {
  const session = await signedIn()
  session.api.me = async () => ({ id: 1 })
  await session.loadUser()
  assert.equal(session.user.id, 1)
  assert.equal(useSessionStore(createPinia()).authenticated, true)
  session.logout()
  assert.equal(session.user, null)
  assert.equal(localStorage.getItem('refresh_token'), null)
  assert.equal(session.authenticated, false)
})

test('tasks can be sorted, completed and cleared on logout', async () => {
  const session = await signedIn()
  const tasks = useTasksStore()
  session.api.tasks = async () => [
    { id: 1, importance: 'low', due: '2026-12-24' },
    { id: 2, importance: 'high' }
  ]
  session.api.editTask = async () => ({ ok: true })
  await tasks.run()
  assert.equal(tasks.shown[0].id, 1)
  tasks.order = 'rank'
  assert.equal(tasks.shown[0].id, 2)
  await tasks.run(tasks.shown[0], { done: true })
  assert.equal(tasks.count(1), 1)
  session.logout()
  assert.equal(tasks.tasks.length, 0)
  assert.equal(tasks.order, 'date')
})

test('late responses cannot restore tasks or profile after logout', async () => {
  const session = await signedIn()
  const tasks = useTasksStore()
  session.api.tasks = async () => [{ id: 2 }]
  session.api.me = async () => ({ id: 1 })
  const pending = [tasks.run(), session.loadUser()]
  session.logout()
  await Promise.all(pending)
  assert.deepEqual(tasks.tasks, [])
  assert.equal(session.user, null)
})
