import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useSearchParams } from 'react-router'
import { ApiError, request } from '../../shared/api/client'

type Status = 'pending' | 'in_progress' | 'ready' | 'delivered'
type Order = { id: number; device_id: number; problem_description: string; status: Status; technician_notes: string | null; created_at: string; delivered_at: string | null }
const labels: Record<Status, string> = { pending: 'Pendiente', in_progress: 'En reparación', ready: 'Lista', delivered: 'Entregada' }
const next: Partial<Record<Status, Status>> = { pending: 'in_progress', in_progress: 'ready', ready: 'delivered' }
const date = (value: string) => new Intl.DateTimeFormat('es-EC', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
const message = (error: unknown) => error instanceof ApiError && error.status === 404 ? 'No se encontró el recurso. Comprueba el número de equipo u orden.' : error instanceof ApiError && error.status === 409 ? 'La orden cambió de estado. Actualiza la página para consultar su estado actual.' : 'No se pudo completar la solicitud. Comprueba la conexión e inténtalo de nuevo.'
const json = (method: string, body: object): RequestInit => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export function WorkOrdersPage() {
  const [searchParams] = useSearchParams()
  const customerId = searchParams.get('customer_id') ?? ''
  const [orders, setOrders] = useState<Order[]>([])
  const [status, setStatus] = useState('')
  const [offset, setOffset] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState<Order | null>(null)
  const [notes, setNotes] = useState('')
  const [device, setDevice] = useState(() => searchParams.get('device_id') ?? '')
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
  const [revision, setRevision] = useState(0)
  const refresh = useCallback(() => setRevision(value => value + 1), [])

  useEffect(() => {
    const controller = new AbortController()
    const params = new URLSearchParams({ limit: '20', offset: String(offset) })
    if (status) params.set('status', status)
    if (customerId) params.set('customer_id', customerId)
    request<Order[]>(`/work-orders?${params}`, { signal: controller.signal })
      .then(data => { setOrders(data); setError('') })
      .catch(err => { if (!controller.signal.aborted) setError(message(err)) })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [status, offset, revision, customerId])

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!Number.isSafeInteger(Number(device)) || Number(device) < 1 || !problem.trim()) { setError('Introduce un número de equipo válido y describe el problema.'); return }
    setBusy(true); setError('')
    try {
      const order = await request<Order>('/work-orders', json('POST', { device_id: Number(device), problem_description: problem.trim() }))
      setDevice(''); setProblem(''); setStatus(''); setOffset(0); setSelected(order); setNotes(''); refresh()
    } catch (err) { setError(message(err)) } finally { setBusy(false) }
  }

  async function open(id: number) {
    setBusy(true); setError('')
    try { const order = await request<Order>(`/work-orders/${id}`); setSelected(order); setNotes(order.technician_notes ?? '') }
    catch (err) { setError(message(err)) } finally { setBusy(false) }
  }

  async function update(body: object, suffix = '') {
    if (!selected) return
    setBusy(true); setError('')
    try { const order = await request<Order>(`/work-orders/${selected.id}${suffix}`, json('PATCH', body)); setSelected(order); setNotes(order.technician_notes ?? ''); refresh() }
    catch (err) { setError(message(err)); if (err instanceof ApiError && err.status === 409) { setSelected(null); refresh() } } finally { setBusy(false) }
  }

  return <div className="orders-page">
    <header className="page-heading"><div><p className="eyebrow">Taller</p><h1>Órdenes de trabajo</h1><p>{customerId ? `Historial del cliente #${customerId}` : 'Consulta y da seguimiento a las reparaciones.'}</p>{customerId && <a href="/">Ver todas las órdenes</a>}</div></header>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="orders-grid"><section className="panel" aria-labelledby="list-title">
      <div className="section-heading"><h2 id="list-title">Órdenes</h2><label>Estado <select value={status} onChange={e => { setLoading(true); setStatus(e.target.value); setOffset(0) }}><option value="">Todos</option>{Object.entries(labels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label></div>
      {loading ? <p role="status">Cargando órdenes…</p> : orders.length === 0 ? <p>No hay órdenes para mostrar.</p> : <ul className="order-list">{orders.map(order => <li key={order.id}><button className="order-row" onClick={() => void open(order.id)} disabled={busy}><span><strong>Orden #{order.id}</strong><small>Equipo #{order.device_id} · {date(order.created_at)}</small><span>{order.problem_description}</span></span><span className="badge">{labels[order.status]}</span></button></li>)}</ul>}
      <div className="pagination"><button type="button" disabled={offset === 0 || loading} onClick={() => { setLoading(true); setOffset(Math.max(0, offset - 20)) }}>Anterior</button><span>Página {offset / 20 + 1}</span><button type="button" disabled={orders.length < 20 || loading} onClick={() => { setLoading(true); setOffset(offset + 20) }}>Siguiente</button></div>
    </section><aside className="side-column"><section className="panel"><h2>Nueva orden</h2><form onSubmit={e => void create(e)}><label>Número de equipo<input type="number" min="1" step="1" required value={device} onChange={e => setDevice(e.target.value)} /></label><label>Problema reportado<textarea required value={problem} onChange={e => setProblem(e.target.value)} rows={3} /></label><button className="primary" disabled={busy}>Crear orden</button></form></section>
    {selected && <section className="panel" aria-labelledby="detail-title"><div className="section-heading"><h2 id="detail-title">Orden #{selected.id}</h2><button type="button" onClick={() => setSelected(null)}>Cerrar</button></div><p><strong>Estado:</strong> {labels[selected.status]}</p><p><strong>Equipo:</strong> #{selected.device_id}</p><p><strong>Problema:</strong> {selected.problem_description}</p><p><strong>Recibida:</strong> {date(selected.created_at)}</p>{selected.delivered_at && <p><strong>Entregada:</strong> {date(selected.delivered_at)}</p>}<form onSubmit={e => { e.preventDefault(); void update({ technician_notes: notes }) }}><label>Notas técnicas<textarea rows={4} value={notes} onChange={e => setNotes(e.target.value)} /></label><button disabled={busy}>Guardar notas</button></form>{next[selected.status] && <button className="primary advance" disabled={busy} onClick={() => void update({ status: next[selected.status] }, '/status')}>Marcar como {labels[next[selected.status]!] .toLowerCase()}</button>}</section>}</aside></div>
  </div>
}
