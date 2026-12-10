<template>
  <div>
    <h1 class="h4 mb-3">{{ $t('myApplications') }}</h1>
    <div v-if="loading" role="status">{{ $t('loading') }}</div>
    <div v-else-if="error" class="alert alert-danger" role="alert">{{ error }}</div>
    <div v-else-if="!applications.length" class="empty-state">{{ $t('empty') }}</div>
    <div v-for="a in applications" :key="a.id" class="card mb-3">
      <div class="card-body">
        <div class="d-flex justify-content-between flex-wrap">
          <div>
            <strong>{{ a.service_name }}</strong>
            <span class="badge ms-2" :class="badgeClass(a.state)">{{ a.state }}</span>
          </div>
          <small class="text-muted">#{{ a.id }} · {{ new Date(a.created_at).toLocaleDateString() }}</small>
        </div>
        <p v-if="a.return_note" class="small text-danger mt-2 mb-1">{{ $t('returnedNote') }}: {{ a.return_note }}</p>

        <div v-if="isOpen(a.id)" class="mt-3">
          <div class="mb-2">
            <label class="form-label" for="doc">{{ $t('attachDoc') }} (PDF/JPG/PNG, ≤ 5 MB)</label>
            <input id="doc" class="form-control" type="file" accept=".pdf,.jpg,.jpeg,.png"
                   @change="e => (file = e.target.files[0])" />
            <button class="btn btn-sm btn-outline-primary mt-1" :disabled="!file" @click="upload(a)">
              {{ $t('upload') }}
            </button>
            <ul class="small mt-1 mb-0">
              <li v-for="d in detail.documents" :key="d.id">{{ d.filename }}</li>
            </ul>
          </div>
          <div class="d-flex flex-wrap gap-2">
            <button class="btn btn-sm btn-primary" @click="submit(a)">{{ $t('submitApp') }}</button>
            <button v-if="a.state === 'Payment pending'" class="btn btn-sm btn-success" @click="pay(a)">
              {{ $t('payNow') }}
            </button>
            <a v-if="payUrl" class="btn btn-sm btn-success" :href="payUrl">{{ $t('openGateway') }}</a>
          </div>
          <p v-if="actionMessage" class="small mt-2 mb-0" role="status">{{ actionMessage }}</p>
          <div v-if="receipt" class="alert alert-success mt-2">
            {{ $t('receipt') }}: <strong>{{ receipt }}</strong>
            <a class="ms-2" :href="`/api/v1${verifyUrl}`" target="_blank">{{ $t('verifyLink') }}</a>
          </div>
          <ol class="small text-muted mt-2">
            <li v-for="(e, i) in detail.events" :key="i">{{ e.from }} → {{ e.to }}</li>
          </ol>
        </div>
        <button v-else class="btn btn-sm btn-link mt-1" @click="openDetail(a)">{{ $t('track') }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'

const applications = ref([])
const loading = ref(true)
const error = ref('')
const detail = ref({ documents: [], events: [] })
const file = ref(null)
const actionMessage = ref('')
const payUrl = ref('')
const receipt = ref('')
const verifyUrl = ref('')
const openId = ref(null)
const route = useRoute()

function isOpen(id) {
  return openId.value === id
}

function badgeClass(state) {
  if (state === 'Ready' || state === 'Approved' || state === 'Paid') return 'bg-success'
  if (state === 'Rejected' || state === 'Returned for correction') return 'bg-danger'
  return 'bg-secondary'
}

onMounted(async () => {
  try {
    applications.value = (await api('/applications/mine')).applications
    if (route.query.open) await openDetail({ id: Number(route.query.open) })
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

async function openDetail(a) {
  actionMessage.value = ''
  payUrl.value = ''
  receipt.value = ''
  try {
    detail.value = (await api(`/applications/${a.id}`)).application
    openId.value = a.id
  } catch (e) {
    actionMessage.value = e.message
  }
}

async function upload(a) {
  const fd = new FormData()
  fd.append('file', file.value)
  try {
    await api(`/applications/${a.id}/documents`, { method: 'POST', body: fd })
    file.value = null
    await openDetail(a)
  } catch (e) {
    actionMessage.value = e.message
  }
}

async function submit(a) {
  try {
    await api(`/applications/${a.id}/submit`, { method: 'POST' })
    await openDetail(a)
    actionMessage.value = ''
  } catch (e) {
    actionMessage.value = e.message
  }
}

async function pay(a) {
  try {
    const body = await api(`/applications/${a.id}/pay`, { method: 'POST' })
    payUrl.value = body.pay_url
    actionMessage.value = `${body.payment.gateway_txn_id} · ₹ ${(body.payment.amount_minor / 100).toFixed(2)}`
  } catch (e) {
    actionMessage.value = e.message
  }
}
</script>

<style scoped>
.empty-state { text-align: center; padding: 2rem; color: #666; background: #fafafa; border: 1px dashed #ccc; border-radius: .5rem; }
</style>
