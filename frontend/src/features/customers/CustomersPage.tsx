import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router'
import { request } from '../../shared/api/client'

type Customer = { id: number; name: string; phone: string; email: string | null }
const empty = { name: '', phone: '', email: '' }
export function CustomersPage() {
  const [customers, setCustomers] = useState<Customer[]>([])
  const [data, setData] = useState(empty)
  const [editing, setEditing] = useState<number | null>(null)
  const [offset, setOffset] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [revision, setRevision] = useState(0)
  const refresh = useCallback(() => setRevision(n => n + 1), [])
  useEffect(() => { const controller = new AbortController(); request<Customer[]>(`/customers?limit=20&offset=${offset}`, { signal: controller.signal }).then(result => { setCustomers(result); setError('') }).catch(() => { if (!controller.signal.aborted) setError('No se pudieron cargar los clientes.') }).finally(() => { if (!controller.signal.aborted) setLoading(false) }); return () => controller.abort() }, [offset, revision])
  async function save(e: FormEvent) {
    e.preventDefault(); if (!data.name.trim() || !data.phone.trim()) { setError('El nombre y el teléfono son obligatorios.'); return }
    setBusy(true); setError('')
    try { await request(`/customers${editing === null ? '' : `/${editing}`}`, { method: editing === null ? 'POST' : 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...data, name: data.name.trim(), phone: data.phone.trim(), email: data.email.trim() || null }) }); setData(empty); setEditing(null); setOffset(0); refresh() } catch { setError('No se pudo guardar el cliente. Revisa los datos y la conexión.') } finally { setBusy(false) }
  }
  return <div><header className="page-heading"><p className="eyebrow">Taller</p><h1>Clientes</h1><p>Consulta y actualiza los datos de tus clientes.</p></header>{error && <p className="error" role="alert">{error}</p>}<div className="orders-grid"><section className="panel"><h2>Clientes registrados</h2>{loading ? <p role="status">Cargando clientes…</p> : customers.length === 0 ? <p>No hay clientes para mostrar.</p> : <ul className="order-list">{customers.map(customer => <li key={customer.id} className="record"><div><strong>{customer.name}</strong><p>{customer.phone}{customer.email && ` · ${customer.email}`}</p></div><div className="record-actions"><button onClick={() => { setEditing(customer.id); setData({ name: customer.name, phone: customer.phone, email: customer.email ?? '' }) }}>Editar</button><Link to={`/devices?customer_id=${customer.id}`}>Ver equipos</Link><Link to={`/?customer_id=${customer.id}`}>Ver historial</Link></div></li>)}</ul>}<div className="pagination"><button disabled={offset === 0 || loading} onClick={() => { setLoading(true); setOffset(Math.max(0, offset - 20)) }}>Anterior</button><span>Página {offset / 20 + 1}</span><button disabled={loading || customers.length < 20} onClick={() => { setLoading(true); setOffset(offset + 20) }}>Siguiente</button></div></section><section className="panel"><h2>{editing === null ? 'Nuevo cliente' : 'Editar cliente'}</h2><form onSubmit={e => void save(e)}><label>Nombre<input required maxLength={120} value={data.name} onChange={e => setData({ ...data, name: e.target.value })} /></label><label>Teléfono<input required maxLength={30} value={data.phone} onChange={e => setData({ ...data, phone: e.target.value })} /></label><label>Correo<input type="email" maxLength={254} value={data.email} onChange={e => setData({ ...data, email: e.target.value })} /></label><button className="primary" disabled={busy}>Guardar cliente</button>{editing !== null && <button type="button" onClick={() => { setEditing(null); setData(empty) }}>Cancelar edición</button>}</form></section></div></div>
}
