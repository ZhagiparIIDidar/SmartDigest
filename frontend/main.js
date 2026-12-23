import { createApp, toRef } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { useSessionStore } from './stores/session.js'
import { router } from './router/index.js'
import './styles/style.css'

const pinia = createPinia()
const session = useSessionStore(pinia)
const { api } = session
const user = toRef(session, 'user')
const sessionError = toRef(session, 'sessionError')
const notice = toRef(session, 'notice')
const token = toRef(session, 'accessToken')

function logout() {
  session.logout()
  router.replace('/login')
}

async function login(name, password) {
  await session.login(name, password)
  await router.replace('/chats')
}

router.beforeEach(async to => {
  const publicPage = ['/login', '/register'].includes(to.path)
  if (!token.value) return publicPage || '/login'
  if (!user.value) {
    try {
      user.value = await api.me()
    } catch (error) {
      if (error.status === 401) return '/login'
      sessionError.value = error.message
      return false
    }
  }
  if (publicPage) return '/digest'
})

const app = createApp(App)
app.use(pinia)
app.provide('session', { api, user, login, logout, sessionError, notice })
app.use(router).mount('#app')
