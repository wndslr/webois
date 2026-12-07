<script setup lang="ts">
import type { Club, EventItem, Room } from '~/types/api'
import type { EventFormPayload } from '~/components/EventForm.vue'

definePageMeta({ middleware: 'organizer' })
useSeoMeta({ title: 'Новое мероприятие', robots: 'noindex' })

const { data: options } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')

const error = ref('')
const pending = ref(false)

async function submit(payload: EventFormPayload) {
  error.value = ''
  pending.value = true
  try {
    const created = await $fetch<EventItem>('/bff/events', { method: 'POST', body: payload })
    await navigateTo(`/events/${created.id}`)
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
    mode="create"
    :clubs="options?.clubs ?? []"
    :rooms="options?.rooms ?? []"
    :error="error"
    :pending="pending"
    submit-label="Создать"
    pending-label="Создаём…"
    @submit="submit"
  >
    <template #title>
      <h1>Новое мероприятие</h1>
    </template>
  </EventForm>
</template>
