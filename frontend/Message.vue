<script setup>
defineProps({ message: { type: Object, required: true } })
const importance = { high: 'Высокая', medium: 'Средняя', low: 'Низкая' }
const format = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
</script>

<template>
  <article>
    <div class="meta">
      <span><strong>{{ message.author }}</strong><small v-if="message.group_name" class="message-group"> · {{ message.group_name }}</small></span>
      <time :datetime="message.created_at">{{ format.format(new Date(message.created_at)) }}</time>
    </div>
    <p>{{ message.text }}</p>
    <small :class="{ high: message.importance === 'high' }">{{ importance[message.importance] }} важность</small>
  </article>
</template>
