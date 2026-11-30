// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { WorkOrdersPage } from './WorkOrdersPage'
import { MemoryRouter } from 'react-router'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

it('loads orders, opens details and advances the status', async () => {
  const order = { id: 1, device_id: 2, problem_description: 'No enciende', status: 'pending', technician_notes: null, created_at: '2026-01-01T12:00:00Z', delivered_at: null }
  const fetchMock = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify([order]), { status: 200 })).mockResolvedValueOnce(new Response(JSON.stringify(order), { status: 200 })).mockResolvedValueOnce(new Response(JSON.stringify({ ...order, status: 'in_progress' }), { status: 200 })).mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }))
  vi.stubGlobal('fetch', fetchMock)
  render(<MemoryRouter><WorkOrdersPage /></MemoryRouter>)
  fireEvent.click(await screen.findByRole('button', { name: /Orden #1/ }))
  fireEvent.click(await screen.findByRole('button', { name: /marcar como en reparación/i }))
  await waitFor(() => expect(fetchMock).toHaveBeenCalledWith('/api/v1/work-orders/1/status', expect.objectContaining({ method: 'PATCH', body: JSON.stringify({ status: 'in_progress' }) })))
  expect(await screen.findByText('En reparación', { selector: 'p' })).toBeTruthy()
})

it('reports a failed connection', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('network')))
  render(<MemoryRouter><WorkOrdersPage /></MemoryRouter>)
  expect((await screen.findByRole('alert')).textContent).toContain('Comprueba la conexión')
})
