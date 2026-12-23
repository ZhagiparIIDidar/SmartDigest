import { createRouter, createWebHistory } from 'vue-router'
import Auth from '../views/Auth.vue'
import Chats from '../views/Chats.vue'
import Tasks from '../views/Tasks.vue'
import Digest from '../views/Digest.vue'
import Settings from '../views/Settings.vue'

export const router = createRouter({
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
