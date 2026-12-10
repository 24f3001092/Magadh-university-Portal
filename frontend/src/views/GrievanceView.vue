<template>
  <div class="mx-auto" style="max-width: 34rem">
    <h1 class="h4 mb-3">{{ $t('grievances') }}</h1>
    <div v-if="message" class="alert" :class="ok ? 'alert-success' : 'alert-danger'" role="alert">{{ message }}</div>
    <form class="card mb-4" @submit.prevent="create">
      <div class="card-body">
        <div class="mb-2">
          <label class="form-label" for="category">{{ $t('category') }}</label>
          <select id="category" v-model="category" class="form-select" required>
            <option value="examination">Examination</option>
            <option value="hostel">Hostel</option>
            <option value="fees">Fees</option>
            <option value="certificate">Certificates</option>
            <option value="anti_ragging">Anti-ragging (committee only)</option>
            <option value="sexual_harassment">Sexual harassment (committee only)</option>
            <option value="other">Other</option>
          </select>
        </div>
        <div class="mb-2">
          <label class="form-label" for="subject">{{ $t('subject') }}</label>
          <input id="subject" v-model="subject" class="form-control" required />
        </div>
        <div class="mb-3">
          <label class="form-label" for="detail">{{ $t('detail') }}</label>
          <textarea id="detail" v-model="detailText" class="form-control" rows="3"></textarea>
        </div>
        <button class="btn btn-primary" type="submit">{{ $t('submitTicket') }}</button>
      </div>
    </form>

    <h2 class="h6">{{ $t('myTickets') }}</h2>
    <div v-if="!tickets.length" class="empty-state">{{ $t('empty') }}</div>
    <div v-for="t in tickets" :key="t.id" class="card mb-2">
      <div class="card-body py-2">
        <strong>{{ t.ticket_no }}</strong> · {{ t.subject }}
        <span class="badge ms-1" :class="t.status === 'resolved' || t.status === 'closed' ? 'bg-success' : 'bg-secondary'">{{ t.status }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const category = ref('examination')
const subject = ref('')
const detailText = ref('')
const tickets = ref([])
const message = ref('')
const ok = ref(false)

onMounted(load)

async function load() {
  try {
    tickets.value = (await api('/grievances/mine')).grievances
  } catch (e) {
    message.value = e.message
    ok.value = false
  }
}

async function create() {
  try {
    const body = await api('/grievances', {
      method: 'POST',
      body: JSON.stringify({ category: category.value, subject: subject.value, detail: detailText.value }),
    })
    ok.value = true
    message.value = `${body.grievance.ticket_no}${body.grievance.note ? ' — ' + body.grievance.note : ''}`
    subject.value = ''
    detailText.value = ''
    await load()
  } catch (e) {
    ok.value = false
    message.value = e.message
  }
}
</script>

<style scoped>
.empty-state { text-align: center; padding: 2rem; color: #666; background: #fafafa; border: 1px dashed #ccc; border-radius: .5rem; }
</style>
