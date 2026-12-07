<script setup lang="ts">
import type { User } from '~/types/api'

const route = useRoute()
const user = useUser()

const fullName = ref('')
const email = ref('')
const password = ref('')

const errors = reactive({ email: '', password: '', general: '' })
const pending = ref(false)

const next = computed(() => {
  const value = String(route.query.next ?? '/')
  return value.startsWith('/') && !value.startsWith('//') && !value.startsWith('/\\') ? value : '/'
})

function resetErrors() {
  errors.email = ''
  errors.password = ''
  errors.general = ''
}

// Разбирает ошибку 422 от API (список { loc, msg }) на поля формы.
function applyValidationErrors(error: unknown): boolean {
  const detail = (error as { data?: { detail?: unknown } } | null)?.data?.detail
  if (!Array.isArray(detail)) return false
  let matched = false
  for (const item of detail as { loc?: unknown[], msg?: string }[]) {
    const field = String(item.loc?.at(-1) ?? '')
    const message = String(item.msg ?? '').replace(/^Value error, /, '')
    if (field === 'password') {
      errors.password = 'Пароль — не короче 15 символов'
      matched = true
    }
    else if (field === 'email') {
      errors.email = 'Проверьте адрес почты'
      matched = true
    }
    else {
      errors.general = errors.general || message
    }
  }
  return matched
}

async function submit() {
  resetErrors()
  pending.value = true
  try {
    const answer = await $fetch<{ loggedIn: boolean, user?: User }>('/bff/register', {
      method: 'POST',
      body: { email: email.value, full_name: fullName.value, password: password.value },
    })
    if (answer.loggedIn && answer.user) {
      user.value = answer.user
      await navigateTo(next.value)
    }
    else {
      // Аккаунт создан, но автоматический вход не удался (например, API перезапустился
      // между двумя запросами BFF) — отправляем человека войти обычным способом.
      await navigateTo({
        path: '/login',
        query: { next: next.value, registered: '1', email: email.value },
      })
    }
  }
  catch (e: unknown) {
    const status = (e as { data?: { detail?: unknown }, status?: number, response?: { status?: number } })
    const code = status?.status ?? status?.response?.status
    if (code === 409) {
      errors.email = 'Этот email уже зарегистрирован'
    }
    else if (!applyValidationErrors(e)) {
      errors.general = apiErrorMessage(e)
    }
  }
  finally {
    pending.value = false
  }
}

useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
</script>

<template>
  <form class="form" @submit.prevent="submit">
    <h1>Регистрация</h1>
    <label class="field">
      <span>Имя</span>
      <input v-model.trim="fullName" autocomplete="name" required minlength="2" maxlength="200">
    </label>
    <label class="field">
      <span>Email</span>
      <input v-model.trim="email" type="email" autocomplete="username" required>
      <span v-if="errors.email" class="form__error" role="alert">{{ errors.email }}</span>
    </label>
    <label class="field">
      <span>Пароль</span>
      <input v-model="password" type="password" autocomplete="new-password" required minlength="15">
      <span v-if="errors.password" class="form__error" role="alert">{{ errors.password }}</span>
    </label>
    <p v-if="errors.general" class="form__error" role="alert">{{ errors.general }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Регистрируем…' : 'Зарегистрироваться' }}</button>
    <NuxtLink class="form__hint" :to="{ path: '/login', query: route.query.next ? { next: route.query.next } : {} }">
      Уже есть аккаунт? Войти
    </NuxtLink>
  </form>
</template>
