import { createApp, watch } from 'vue'
import router from './router/index.js'
import App from './App.vue'
import { createPinia } from 'pinia'
import { useSessionStore } from './stores/session.js'
import './assets/style.css'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
const session = useSessionStore(pinia)
watch(() => session.authenticated, loggedIn => {
  if (!loggedIn) {
    router.replace('/login')
  }
}, { flush: 'sync' })

router.beforeEach(async to => {
  const publicPage = ['/login', '/register'].includes(to.path)
  if (!session.authenticated) return publicPage || '/login'
  try {
    await session.loadUser()
  } catch (error) {
    return error.status === 401 ? '/login' : false
  }
  if (!session.authenticated) return '/login'
  if (publicPage) return '/digest'
})

app.use(router).mount('#app')
