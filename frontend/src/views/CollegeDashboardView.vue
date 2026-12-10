<template>
  <div>
    <h1 class="h4 mb-3">{{ $t('collegeDashboard') }}</h1>
    <div v-if="loading" role="status">{{ $t('loading') }}</div>
    <div v-else-if="error" class="alert alert-danger" role="alert">{{ error }}</div>
    <template v-else>
      <p class="text-muted">{{ dash.college.name_en }} ·
        <span class="badge" :class="dash.college.verified ? 'bg-success' : 'bg-warning text-dark'">
          {{ dash.college.verified ? $t('verified') : $t('unverified') }}
        </span>
      </p>
      <p>{{ $t('pendingVerifications') }}: <strong>{{ dash.pending_verifications }}</strong></p>

      <h2 class="h6 mt-3">{{ $t('setupChecklist') }}</h2>
      <ul class="list-group mb-3">
        <li v-for="item in dash.checklist" :key="item.item" class="list-group-item d-flex justify-content-between">
          <span>{{ item.label_en }}</span>
          <span>{{ item.done ? '✅' : '⬜' }}</span>
        </li>
      </ul>

      <h2 class="h6">{{ $t('pendingApps') }}</h2>
      <div v-if="!pending.length" class="empty-state">{{ $t('empty') }}</div>
      <div v-for="a in pending" :key="a.id" class="card mb-2">
        <div class="card-body d-flex justify-content-between align-items-center flex-wrap">
          <span>#{{ a.id }} · {{ a.service_name }}</span>
          <button class="btn btn-sm btn-primary" @click="verify(a)">{{ $t('verify') }}</button>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const dash = ref({ college: {}, checklist: [], pending_verifications: 0 })
const pending = ref([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    dash.value = await api('/college/dashboard')
    pending.value = (await api('/applications/pending/college')).applications
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

async function verify(a) {
  try {
    await api(`/applications/${a.id}/review`, { method: 'POST', body: JSON.stringify({ decision: 'verify' }) })
    pending.value = pending.value.filter((p) => p.id !== a.id)
    dash.value.pending_verifications -= 1
  } catch (e) {
    error.value = e.message
  }
}
</script>

<style scoped>
.empty-state { text-align: center; padding: 2rem; color: #666; background: #fafafa; border: 1px dashed #ccc; border-radius: .5rem; }
</style>
