<script setup lang="ts">
import type { Club, EventItem, Room } from '~/types/api'

export type EventFormPayload = {
  title: string
  description: string
  club_id: number | null
  room_id: number | null
  starts_at: string
  ends_at: string
  capacity: number
}

const props = defineProps<{
  mode: 'create' | 'edit'
  clubs: Club[]
  rooms: Room[]
  event?: EventItem | null
  error?: string
  pending?: boolean
  submitLabel: string
  pendingLabel: string
}>()

const emit = defineEmits<{ submit: [payload: EventFormPayload] }>()

const initialDateTime = props.event
  ? tomskDateTimeParts(props.event.starts_at)
  : { date: '', time: '18:00' }
const initialEnd = props.event ? tomskDateTimeParts(props.event.ends_at).time : '20:00'

const onlyClub = props.mode === 'create' && props.clubs.length === 1 ? props.clubs[0]!.id : null

const form = reactive({
  title: props.event?.title ?? '',
  description: props.event?.description ?? '',
  club_id: (props.event?.club_id ?? onlyClub) as number | null,
  room_id: props.event?.room_id ?? (null as number | null),
  date: initialDateTime.date,
  start: initialDateTime.time,
  end: initialEnd,
  capacity: props.event?.capacity ?? 30,
})

// При изменении — клуб менять нельзя (в API PATCH нет такого поля), показываем его как текст.
const clubName = computed(
  () => props.event?.club.name ?? props.clubs.find(c => c.id === form.club_id)?.name ?? '',
)
const room = computed(() => props.rooms.find(r => r.id === form.room_id))

function submit() {
  emit('submit', {
    title: form.title,
    description: form.description,
    club_id: form.club_id,
    room_id: form.room_id,
    starts_at: fromTomskParts(form.date, form.start),
    ends_at: fromTomskParts(form.date, form.end),
    capacity: form.capacity,
  })
}
</script>

<template>
  <form class="form form--wide" @submit.prevent="submit">
    <slot name="title" />

    <label class="field">
      <span>Название</span>
      <input v-model.trim="form.title" required minlength="3" maxlength="200">
    </label>

    <label class="field">
      <span>Описание</span>
      <textarea v-model.trim="form.description" rows="4" maxlength="5000" />
    </label>

    <div class="form__row">
      <label v-if="mode === 'create'" class="field">
        <span>Клуб</span>
        <select v-model.number="form.club_id" required>
          <option :value="null" disabled>Выберите клуб</option>
          <option v-for="club in clubs" :key="club.id" :value="club.id">{{ club.name }}</option>
        </select>
      </label>
      <p v-else class="field">
        <span>Клуб</span>
        <span class="form__static">{{ clubName }}</span>
      </p>
      <label class="field">
        <span>Аудитория</span>
        <select v-model.number="form.room_id" required>
          <option :value="null" disabled>Выберите аудиторию</option>
          <option v-for="r in rooms" :key="r.id" :value="r.id">{{ r.name }} — до {{ r.capacity }} мест</option>
        </select>
      </label>
    </div>

    <div class="form__row">
      <label class="field">
        <span>Дата</span>
        <input v-model="form.date" type="date" required>
      </label>
      <label class="field">
        <span>Начало</span>
        <input v-model="form.start" type="time" required>
      </label>
      <label class="field">
        <span>Конец</span>
        <input v-model="form.end" type="time" required>
      </label>
      <label class="field">
        <span>Мест</span>
        <input v-model.number="form.capacity" type="number" required min="1" :max="room?.capacity ?? 1000">
      </label>
    </div>

    <p class="form__hint">Время — по Томску. После создания мероприятие уходит на модерацию.</p>
    <p v-if="error" class="form__error" role="alert">{{ error }}</p>
    <button class="button" :disabled="pending">{{ pending ? pendingLabel : submitLabel }}</button>
  </form>
</template>
