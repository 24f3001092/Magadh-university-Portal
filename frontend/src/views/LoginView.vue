<template>
  <div class="mx-auto" style="max-width: 26rem">
    <h1 class="h4 mb-3">{{ $t('loginTitle') }}</h1>
    <div v-if="error" class="alert alert-danger" role="alert">{{ error }}</div>
    <form @submit.prevent="submit">
      <div class="mb-3">
        <label class="form-label" for="identifier">{{ $t('identifier') }}</label>
        <input id="identifier" v-model="identifier" class="form-control" required autocomplete="username" />
      </div>
      <div class="mb-3">
        <label class="form-label" for="password">{{ $t('password') }}</label>
        <input id="password" v-model="password" type="password" class="form-control" required autocomplete="current-password" />
      </div>
      <button class="btn btn-primary w-100" :disabled="auth.loading" type="submit">{{ $t('login') }}</button>
    </form>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const identifier = ref('')
const password = ref('')
const error = ref('')

async function submit() {
  error.value = ''
  try {
    await auth.login(identifier.value, password.value)
    router.push('/dashboard')
  } catch (e) {
    error.value = e.message === 'two_fa_required' ? '' : e.message
    if (e.message === 'two_fa_required') {
      error.value = 'This account needs a two-factor code. Please log in from the main website login page.'
    }
  }
}
</script>
