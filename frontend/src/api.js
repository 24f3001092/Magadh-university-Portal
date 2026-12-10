export async function api(path, options = {}) {
  const csrf = document.cookie
    .split('; ')
    .find((row) => row.startsWith('csrf_token='))
    ?.split('=')[1]
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
  if (csrf) headers['X-CSRF-Token'] = decodeURIComponent(csrf)
  const isForm = options.body instanceof FormData
  if (isForm) delete headers['Content-Type']
  const resp = await fetch(`/api/v1${path}`, { ...options, headers, credentials: 'same-origin' })
  const body = await resp.json().catch(() => ({}))
  if (!resp.ok) throw new Error(body.error || `Request failed (${resp.status})`)
  return body
}
