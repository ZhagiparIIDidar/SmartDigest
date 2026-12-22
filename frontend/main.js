import { createApp, ref } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import Auth from './Auth.vue'
import Chats from './Chats.vue'
import Tasks from './Tasks.vue'
import Digest from './Digest.vue'
import Settings from './Settings.vue'
import { createApi } from './api.js'
import './style.css'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: Auth },
    { path: '/register', component: Auth },
    { path: '/chats', component: Chats },
    { path: '/tasks', component: Tasks },
    { path: '/digest', component: Digest },
    { path: '/settings', component: Settings },
    { path: '/:pathMatch(.*)*', redirect: '/digest' },
  ],
})

const token = ref(localStorage.getItem('access_token'))
const refreshToken = ref(localStorage.getItem('refresh_token'))
const user = ref(null)
const sessionError = ref('')
const notice = ref('')

function logout() {
  token.value = null
  refreshToken.value = null
  user.value = null
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  router.replace('/login')
}

const api = createApi(() => token.value, () => {
  if (token.value) notice.value = 'Сеанс завершён. Войдите снова.'
  logout()
}, () => refreshToken.value, result => {
  token.value = result.access_token
  refreshToken.value = result.refresh_token
  localStorage.setItem('access_token', token.value)
  localStorage.setItem('refresh_token', refreshToken.value)
})

async function login(name, password) {
  const result = await api.login(name, password)
  if (!result.access_token) throw new Error('Сервер не вернул токен доступа.')
  token.value = result.access_token
  refreshToken.value = result.refresh_token
  localStorage.setItem('access_token', token.value)
  localStorage.setItem('refresh_token', refreshToken.value)
  notice.value = ''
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
app.provide('session', { api, user, login, logout, sessionError, notice })
app.use(router).mount('#app')
