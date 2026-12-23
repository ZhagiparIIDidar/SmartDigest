<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, Eye, EyeOff, Newspaper, Sparkle } from 'lucide-vue-next'

import { useSessionStore } from '../stores/session.js'
import { storeToRefs } from 'pinia'
const session = useSessionStore()
const { login, register } = session
const { notice } = storeToRefs(session)
const router = useRouter()
const registering = useRoute().path === '/register'
const name = ref('')
const email = ref('')
const password = ref('')
const birthDate = ref('')
const profile = ref('student')
const subtype = ref('employee')
const visible = ref(false)
const busy = ref(false)
const error = ref('')
const today = new Date().toLocaleDateString('sv-SE')

async function submit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    if (registering) {
      const data = {
        username: name.value, email: email.value, password: password.value,
        birth_date: birthDate.value, profile_type: profile.value,
      }
      if (profile.value === 'working') data.work_subtype = subtype.value
      await register(data)
      notice.value = 'Аккаунт создан. Войдите с новым паролем.'
      await router.replace('/login')
    } else {
      await login(name.value, password.value)
      await router.replace('/chats')
    }
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="entry">
    <section class="intro">
      <h1>Главное <br>из ваших чатов</h1>
      <p>Важные сообщения, события и задачи в одном дайджесте.</p>
      <div class="art" aria-hidden="true">
        <div class="paper">
          <div class="mast"><Newspaper :size="32" /> Day News</div>
          <div class="print"><div class="sunrise"></div><div class="lines"></div></div>
          <div class="lines short"></div>
        </div>
        <Sparkle class="star" :size="68" fill="black" :stroke-width="1" />
        <Sparkle class="small-star" :size="32" fill="black" />
      </div>
    </section>
    <form class="auth" @submit.prevent="submit">
      <h2>{{ registering ? 'Регистрация' : 'Вход' }}</h2>
      <p v-if="notice" role="status">{{ notice }}</p>
      <label>{{ registering ? 'Логин' : 'Логин или почта' }}
        <input v-model.trim="name" required pattern=".*\S.*" autocomplete="username"
          :placeholder="registering ? 'Ваш логин' : 'name@example.com'">
      </label>
      <label v-if="registering">Почта
        <input v-model.trim="email" required type="email" autocomplete="email">
      </label>
      <label>Пароль
        <span class="password">
          <input v-model="password" :type="visible ? 'text' : 'password'" required
            :autocomplete="registering ? 'new-password' : 'current-password'"
            :minlength="registering ? 8 : 1" :placeholder="registering ? 'Минимум 8 символов' : 'Введите пароль'">
          <button class="icon" type="button" :aria-label="visible ? 'Скрыть пароль' : 'Показать пароль'" @click="visible = !visible">
            <EyeOff v-if="visible" /><Eye v-else />
          </button>
        </span>
      </label>
      <template v-if="registering">
        <label>Дата рождения<input v-model="birthDate" type="date" required :max="today"></label>
        <label>Профиль
          <select v-model="profile">
            <option value="student">Ученик или студент</option>
            <option value="working">Работающий человек</option>
            <option value="elderly">Пожилой человек</option>
          </select>
        </label>
        <label v-if="profile === 'working'">Занятость
          <select v-model="subtype">
            <option value="employee">Сотрудник организации</option>
            <option value="freelancer">Фрилансер</option>
            <option value="seller">Продавец</option>
          </select>
        </label>
      </template>
      <p v-if="error" role="alert">{{ error }}</p>
      <button class="primary" :disabled="busy">
        {{ busy ? 'Подождите…' : registering ? 'Создать аккаунт' : 'Войти' }} <ArrowRight />
      </button>
      <p class="switch">{{ registering ? 'Уже есть аккаунт?' : 'Нет аккаунта?' }}
        <RouterLink :to="registering ? '/login' : '/register'" @click="notice = ''">
          {{ registering ? 'Войти' : 'Зарегистрироваться' }}
        </RouterLink>
      </p>
    </form>
  </div>
</template>
