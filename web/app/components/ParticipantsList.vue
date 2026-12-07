<script setup lang="ts">
import type { Participant } from '~/types/api'

const props = defineProps<{ eventId: number }>()

// server: false — список участников не должен попасть в HTML, который рендерит сервер:
// и чтобы он не кешировался вместе со страницей, и чтобы curl без куки не увидел фамилий.
const { data, status } = await useFetch<Participant[]>(
  () => `/bff/events/${props.eventId}/participants`,
  { server: false },
)
</script>

<template>
  <section class="participants">
    <h2>Участники{{ data ? ` (${data.length})` : '' }}</h2>
    <p v-if="status === 'pending'" class="form__hint">Загружаем список…</p>
    <p v-else-if="status === 'error'" class="form__error">Не удалось загрузить список участников.</p>
    <p v-else-if="data && data.length === 0" class="form__hint">Пока никто не записался.</p>
    <ul v-else-if="data" class="participants__list">
      <li v-for="p in data" :key="p.user_id">
        <span>{{ p.full_name }}</span>
        <span class="participants__when">{{ formatDateTime(p.created_at) }}</span>
      </li>
    </ul>
  </section>
</template>
