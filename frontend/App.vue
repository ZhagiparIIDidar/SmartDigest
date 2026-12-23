<script setup>
import { Newspaper, Settings, LogOut, Sparkles } from 'lucide-vue-next'
import { ref } from 'vue'
import SubscriptionModal from './components/SubscriptionModal.vue'
import { useSessionStore } from './stores/session.js'
import { storeToRefs } from 'pinia'
const session = useSessionStore()
const { logout } = session
const { user, sessionError } = storeToRefs(session)
const subscriptionOpen = ref(false)
</script>

<template>
  <header>
    <div class="wrap bar">
      <RouterLink class="brand" :to="user ? '/digest' : '/login'">
        <Newspaper :size="32" /> Day News
      </RouterLink>
      <nav v-if="user">
        <RouterLink to="/digest">Дайджест</RouterLink>
        <RouterLink to="/tasks">Задачи</RouterLink>
        <RouterLink to="/chats">Чаты</RouterLink>
        <button class="pro-button" @click="subscriptionOpen = true"><Sparkles :size="17" /> Pro</button>
        <RouterLink to="/settings" aria-label="Настройки"><Settings /></RouterLink>
        <button class="icon" aria-label="Выйти" title="Выйти" @click="logout"><LogOut /></button>
      </nav>
    </div>
  </header>
  <main class="wrap">
    <section v-if="sessionError" class="narrow">
      <p role="alert">{{ sessionError }}</p>
      <button class="primary" @click="$router.go(0)">Повторить</button>
    </section>
    <RouterView v-else :key="$route.path" />
  </main>
  <SubscriptionModal :open="subscriptionOpen" @close="subscriptionOpen = false" />
</template>

<style>
@media (max-width: 900px) {
  .bar, nav { flex-wrap: wrap; }
  nav { gap: 12px; }
}
</style>
