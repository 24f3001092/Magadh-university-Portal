<template>
  <div>
    <h1 class="h4 mb-3">{{ $t('servicesTitle') }}</h1>
    <div v-if="loading" role="status">{{ $t('loading') }}</div>
    <div v-else-if="error" class="alert alert-danger" role="alert">{{ error }}</div>
    <div v-else class="row g-3">
      <div v-for="s in services" :key="s.slug" class="col-12 col-md-6 col-lg-4">
        <div class="card h-100">
          <div class="card-body">
            <h2 class="h6">{{ $i18n.locale === 'hi' && s.name_hi ? s.name_hi : s.name_en }}</h2>
            <p class="small text-muted mb-1">
              {{ $t('fee') }}: ₹ {{ (s.fee_minor / 100).toFixed(2) }} ·
              {{ $t('processingDays') }}: {{ s.processing_days }}
            </p>
            <p v-if="s.output_document" class="small mb-2">{{ s.output_document }}</p>
            <button class="btn btn-sm btn-primary" @click="select(s)">{{ $t('apply') }}</button>
          </div>
        </div>
      </div>
      <div v-if="!services.length" class="empty-state">{{ $t('empty') }}</div>
    </div>

    <div v-if="selected" class="card mt-4">
      <div class="card-body">
        <h2 class="h5">{{ $t('applyFor') }} {{ selected.name_en }}</h2>
        <div v-if="formError" class="alert alert-danger" role="alert">{{ formError }}</div>
        <form @submit.prevent="apply">
          <div v-for="f in selected.fields" :key="f.key" class="mb-2">
            <label class="form-label" :for="f.key">{{ f.label_en }}<span v-if="f.required"> *</span></label>
            <input :id="f.key" v-model="form[f.key]" class="form-control" :required="f.required" />
          </div>
          <div class="d-flex gap-2">
            <button class="btn btn-primary" type="submit">{{ $t('createDraft') }}</button>
            <button class="btn btn-outline-secondary" type="button" @click="selected = null">{{ $t('cancel') }}</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'

const services = ref([])
const loading = ref(true)
const error = ref('')
const selected = ref(null)
const form = ref({})
const formError = ref('')
const router = useRouter()

onMounted(async () => {
  try {
    services.value = (await api('/services')).services
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

async function select(s) {
  selected.value = s
  form.value = {}
  formError.value = ''
}

async function apply() {
  formError.value = ''
  try {
    const body = await api('/applications', {
      method: 'POST',
      body: JSON.stringify({ service: selected.value.slug, fields: form.value }),
    })
    router.push({ name: 'applications', query: { open: body.application.id } })
  } catch (e) {
    formError.value = e.message
  }
}
</script>

<style scoped>
.empty-state { text-align: center; padding: 2rem; color: #666; background: #fafafa; border: 1px dashed #ccc; border-radius: .5rem; }
</style>
