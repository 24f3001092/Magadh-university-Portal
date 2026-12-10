<template>
  <div>
    <h1 class="h4 mb-3">{{ $t('myResults') }}</h1>
    <div v-if="loading" role="status">{{ $t('loading') }}</div>
    <div v-else-if="error" class="alert alert-danger" role="alert">{{ error }}</div>
    <div v-else-if="!results.length" class="empty-state">{{ $t('empty') }}</div>
    <table v-else class="table table-striped align-middle">
      <thead><tr><th scope="col">{{ $t('subject') }}</th><th scope="col">{{ $t('marks') }}</th><th scope="col">{{ $t('status') }}</th><th scope="col">{{ $t('reason') }}</th></tr></thead>
      <tbody>
        <tr v-for="(r, i) in results" :key="i">
          <td>{{ r.subject }}</td>
          <td>{{ r.marks ?? '—' }}</td>
          <td><span class="badge" :class="r.status === 'Pass' ? 'bg-success' : (r.status === 'Absent' || r.status === 'Pending' ? 'bg-warning text-dark' : 'bg-danger')">{{ r.status }}</span></td>
          <td>{{ r.reason || '—' }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const results = ref([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    results.value = (await api('/results/me')).results
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.empty-state { text-align: center; padding: 2rem; color: #666; background: #fafafa; border: 1px dashed #ccc; border-radius: .5rem; }
</style>
