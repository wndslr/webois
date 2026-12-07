<script setup lang="ts">
import type { Club, EventItem, Room } from '~/types/api'
import type { EventFormPayload } from '~/components/EventForm.vue'

definePageMeta({ middleware: 'auth' })

const route = useRoute()
const user = useUser()

const { data: event, error: loadError } = await useFetch<EventItem>(() => `/api/events/${route.params.id}`)
if (loadError.value) {
  const notFound = loadError.value.status === 404 || loadError.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого мероприятия нет' : 'Не удалось загрузить мероприятие',
    fatal: true,
  })
}

// Право редактировать то же, что и видимость кнопки «Изменить» на странице мероприятия:
// администратор — всегда, организатор — только для своего клуба. Проверяем здесь ещё раз,
// чтобы прямой заход на /edit без прав давал понятный 403, а не форму с чужим мероприятием.
const canManage = user.value
  && event.value
  && (user.value.role === 'admin' || (user.value.role === 'organizer' && user.value.clubs.some(c => c.id === event.value!.club_id)))

if (!canManage) {
  throw createError({
    status: 403,
    statusText: 'Forbidden',
    message: 'Изменять мероприятие может только организатор его клуба или администратор',
    fatal: true,
  })
}

const { data: options } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')

useSeoMeta({ title: () => `Изменить: ${event.value?.title}`, robots: 'noindex' })

const error = ref('')
const pending = ref(false)

async function submit(payload: EventFormPayload) {
  error.value = ''
  pending.value = true
  try {
    // club_id на изменение не отправляем — API его в PATCH не принимает: клуб мероприятия неизменен.
    const { club_id: _club_id, ...patch } = payload
    await $fetch(`/bff/events/${route.params.id}`, { method: 'PATCH', body: patch })
    await navigateTo(`/events/${route.params.id}`)
  }
  catch (e) {
    error.value = apiErrorMessage(e)
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <EventForm
    v-if="event"
    mode="edit"
    :clubs="options?.clubs ?? []"
    :rooms="options?.rooms ?? []"
    :event="event"
    :error="error"
    :pending="pending"
    submit-label="Сохранить"
    pending-label="Сохраняем…"
    @submit="submit"
  >
    <template #title>
      <h1>Изменить мероприятие</h1>
    </template>
  </EventForm>
</template>
