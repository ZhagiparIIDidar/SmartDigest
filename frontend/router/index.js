import { createRouter, createWebHistory } from 'vue-router'
import Auth from '../views/Auth.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: Auth },
    { path: '/register', component: Auth },
    { path: '/chats', component: () => import('../views/Chats.vue') },
    { path: '/tasks', component: () => import('../views/Tasks.vue') },
    { path: '/digest', component: () => import('../views/Digest.vue') },
    { path: '/settings', component: () => import('../views/Settings.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/digest' },
  ],
})
