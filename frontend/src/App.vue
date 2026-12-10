<template>
  <div class="banner text-center py-1 small">Prototype. Not an official Magadh University website.</div>
  <nav class="navbar navbar-expand bg-light">
    <div class="container">
      <router-link class="navbar-brand fw-bold" to="/">Magadh University</router-link>
      <div class="ms-auto d-flex gap-2 align-items-center">
        <select v-model="$i18n.locale" class="form-select form-select-sm w-auto" aria-label="Language">
          <option value="en">English</option>
          <option value="hi">हिन्दी</option>
        </select>
        <template v-if="auth.user">
          <span class="small text-muted">{{ auth.user.name }} ({{ auth.user.role }})</span>
          <button class="btn btn-sm btn-outline-secondary" @click="logout">Logout</button>
        </template>
        <router-link v-else class="btn btn-sm btn-primary" to="/login">Login</router-link>
      </div>
    </div>
  </nav>
  <main class="container py-3">
    <router-view />
  </main>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

const { locale } = useI18n()
const auth = useAuthStore()
const router = useRouter()

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<style>
.banner { background: #222; color: #ffd; }
</style>
