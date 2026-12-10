// Thin client for the Task 3 API. Every call returns parsed JSON or throws an
// Error whose message is the API's own, human-readable "message".
const BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

async function request(path, options = {}) {
  let res
  try {
    res = await fetch(BASE_URL + path, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch {
    throw new Error(`Can't reach the API at ${BASE_URL}. Is it running?`)
  }
  const body = await res.json().catch(() => null)
  if (!res.ok) {
    throw new Error(body?.message || `Request failed (${res.status})`)
  }
  return body
}

export const api = {
  baseUrl: BASE_URL,
  health: () => request('/health'),
  customers: () => request('/customers'),
  recipients: (customerId) => request(`/customers/${customerId}/recipients`),
  transfers: (customerId, status) =>
    request(`/customers/${customerId}/transfers${status ? `?status=${status}` : ''}`),
  createTransfer: (customerId, recipientId, amount) =>
    request('/transfers', {
      method: 'POST',
      // amount is sent as the string the user typed: no float rounding on the way.
      body: JSON.stringify({ customerId, recipientId, amount }),
    }),
  cancelTransfer: (id) => request(`/transfers/${id}/cancel`, { method: 'PATCH' }),
}
