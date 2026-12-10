import { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'

const STATUSES = ['PENDING', 'PAID', 'FAILED', 'CANCELLED']

const formatDate = (iso) =>
  new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })

export default function App() {
  const [healthy, setHealthy] = useState(null)
  const [customers, setCustomers] = useState([])
  const [customerId, setCustomerId] = useState('')
  const [recipients, setRecipients] = useState([])
  const [transfers, setTransfers] = useState([])
  const [statusFilter, setStatusFilter] = useState('')
  const [listError, setListError] = useState('')

  // Health + customers once on load.
  useEffect(() => {
    api.health().then(() => setHealthy(true)).catch(() => setHealthy(false))
    api
      .customers()
      .then((list) => {
        setCustomers(list)
        if (list.length) setCustomerId(String(list[0].id))
      })
      .catch((e) => setListError(e.message))
  }, [])

  // Recipients whenever the customer changes.
  useEffect(() => {
    if (!customerId) return
    api.recipients(customerId).then(setRecipients).catch(() => setRecipients([]))
  }, [customerId])

  const loadTransfers = useCallback(() => {
    if (!customerId) return
    setListError('')
    api
      .transfers(customerId, statusFilter)
      .then(setTransfers)
      .catch((e) => setListError(e.message))
  }, [customerId, statusFilter])

  useEffect(loadTransfers, [loadTransfers])

  const cancel = async (id) => {
    try {
      await api.cancelTransfer(id)
    } catch (e) {
      setListError(e.message) // e.g. 409 "Transfer 3 is PAID; only PENDING ..."
    }
    loadTransfers()
  }

  return (
    <div className="page">
      <header>
        <h1>
          <span className="brand">wiremit</span> transfers
        </h1>
        <span className={`health ${healthy ? 'ok' : healthy === false ? 'down' : ''}`}>
          {healthy === null ? 'Checking API…' : healthy ? 'API online' : 'API offline'}
        </span>
      </header>

      <label className="customer-picker">
        Signed in as (demo)
        <select value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
          {customers.map((c) => (
            <option key={c.id} value={c.id}>
              {c.fullName} (#{c.id})
            </option>
          ))}
        </select>
      </label>

      <main>
        <NewTransfer
          customerId={customerId}
          recipients={recipients}
          onCreated={loadTransfers}
        />

        <section className="card">
          <div className="card-head">
            <h2>Transfers</h2>
            <div className="chips">
              {['', ...STATUSES].map((s) => (
                <button
                  key={s || 'ALL'}
                  className={statusFilter === s ? 'chip active' : 'chip'}
                  onClick={() => setStatusFilter(s)}
                >
                  {s || 'All'}
                </button>
              ))}
            </div>
          </div>

          {listError && <p className="error">{listError}</p>}

          {transfers.length === 0 ? (
            <p className="muted">No transfers{statusFilter && ` with status ${statusFilter}`}.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Recipient</th>
                  <th className="num">Amount</th>
                  <th className="num">Fee</th>
                  <th className="num">Total</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {transfers.map((t) => (
                  <tr key={t.id}>
                    <td>{t.id}</td>
                    <td>{t.recipientName}</td>
                    <td className="num">${t.amount}</td>
                    <td className="num">${t.fee}</td>
                    <td className="num strong">${t.total}</td>
                    <td>
                      <span className={`badge ${t.status.toLowerCase()}`}>{t.status}</span>
                    </td>
                    <td className="muted">{formatDate(t.createdAt)}</td>
                    <td>
                      {t.status === 'PENDING' && (
                        <button className="link danger" onClick={() => cancel(t.id)}>
                          Cancel
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </main>

      <footer className="muted">API: {api.baseUrl}</footer>
    </div>
  )
}

function NewTransfer({ customerId, recipients, onCreated }) {
  const [recipientId, setRecipientId] = useState('')
  const [amount, setAmount] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [created, setCreated] = useState(null)

  // Default to the first recipient of the selected customer.
  useEffect(() => {
    setRecipientId(recipients[0] ? String(recipients[0].id) : '')
  }, [recipients])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    setCreated(null)
    try {
      // No client-side range check on purpose: the API is the single source
      // of truth, and the demo shows its 400 message for invalid amounts.
      const t = await api.createTransfer(Number(customerId), Number(recipientId), amount.trim())
      setCreated(t)
      setAmount('')
      onCreated()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="card">
      <h2>Send money</h2>
      <form onSubmit={submit}>
        <label>
          Recipient
          <select value={recipientId} onChange={(e) => setRecipientId(e.target.value)}>
            {recipients.length === 0 && <option value="">No saved recipients</option>}
            {recipients.map((r) => (
              <option key={r.id} value={r.id}>
                {r.fullName}
              </option>
            ))}
          </select>
        </label>

        <label>
          Amount (USD)
          <input
            inputMode="decimal"
            placeholder="10.00 – 1,000.00"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
          />
        </label>
        <p className="hint">Fee: 3% of the amount, minimum $2.00.</p>

        <button className="primary" disabled={busy || !recipientId || !amount.trim()}>
          {busy ? 'Sending…' : 'Send transfer'}
        </button>
      </form>

      {error && <p className="error">{error}</p>}
      {created && (
        <div className="success">
          Transfer #{created.id} created: ${created.amount} + ${created.fee} fee ={' '}
          <strong>${created.total}</strong> ({created.status})
        </div>
      )}
    </section>
  )
}
