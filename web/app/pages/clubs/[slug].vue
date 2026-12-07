<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()

const { data: club, error: clubError } = await useFetch<Club>(
  () => `/api/clubs/slug/${route.params.slug}`,
)

if (clubError.value) {
  const notFound = clubError.value.status === 404
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого клуба нет' : 'Не удалось загрузить клуб',
    fatal: true,
  })
}

const clubId = computed(() => club.value?.id)

const { data: events } = await useFetch<EventPage>('/api/events', {
  query: { club_id: clubId, size: 100 },
})

const description = computed(() => club.value?.description ?? '')

useSeoMeta({
  title: () => club.value?.name,
  description,
  ogTitle: () => club.value?.name,
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogUrl: () => `${config.public.siteUrl}/clubs/${route.params.slug}`,
  ogType: 'website',
  ogSiteName: 'WEB-ОИС',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <article v-if="club" class="club">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <h1>{{ club.name }}</h1>
    <p class="club__description">{{ club.description }}</p>

    <p v-if="!events?.items.length" class="empty">У клуба пока нет мероприятий</p>
    <div v-else class="grid">
      <EventCard v-for="event in events.items" :key="event.id" :event="event" />
    </div>
  </article>
</template>
