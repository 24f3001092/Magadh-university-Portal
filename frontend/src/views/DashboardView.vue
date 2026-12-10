<template>
  <div>
    <h1 class="h4">{{ $t('dashboard') }}</h1>
    <div v-if="auth.loading" role="status">{{ $t('loading') }}</div>
    <div v-else-if="auth.user" class="alert alert-info">
      {{ $t('welcome', { name: auth.user.name }) }} — role: {{ auth.user.role }}
    </div>
    <div v-else class="empty-state">{{ $t('empty') }}</div>
    <p class="text-muted small">
      Phase 1 dashboard shell. College dashboards and approval workflows arrive in Phase 2.
    </p>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
onMounted(() => auth.me())
</script>

<style scoped>
.empty-state {
  text-align: center;
  padding: 2rem;
  color: #666;
  background: #fafafa;
  border: 1px dashed #ccc;
  border-radius: 0.5rem;
}
</style>
