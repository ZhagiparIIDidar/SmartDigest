<script setup>
import { inject } from 'vue'
import { Newspaper, Settings, LogOut } from 'lucide-vue-next'
const { user, logout, sessionError } = inject('session')
</script>

<template>
  <header>
    <div class="wrap bar">
      <RouterLink class="brand" :to="user ? '/digest' : '/login'">
        <Newspaper :size="32" /> Day News
      </RouterLink>
      <nav v-if="user">
        <RouterLink to="/digest">Дайджест</RouterLink>
        <RouterLink to="/chats">Чаты</RouterLink>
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
</template>
