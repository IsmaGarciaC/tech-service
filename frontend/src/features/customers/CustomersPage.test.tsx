// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { CustomersPage } from './CustomersPage'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })
it('creates a customer and links to their devices and history', async () => {
  const customer = { id: 1, name: 'Ana', phone: '123', email: null }
  const mock = vi.fn().mockResolvedValueOnce(new Response('[]')).mockResolvedValueOnce(new Response(JSON.stringify(customer), { status: 201 })).mockResolvedValueOnce(new Response(JSON.stringify([customer])))
  vi.stubGlobal('fetch', mock)
  render(<MemoryRouter><CustomersPage /></MemoryRouter>)
  await screen.findByText('No hay clientes para mostrar.')
  fireEvent.change(screen.getByLabelText('Nombre'), { target: { value: 'Ana' } })
  fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '123' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar cliente' }))
  await waitFor(() => expect(mock).toHaveBeenCalledWith('/api/v1/customers', expect.objectContaining({ method: 'POST', body: JSON.stringify({ name: 'Ana', phone: '123', email: null }) })))
  expect((await screen.findByText('Ver equipos')).getAttribute('href')).toBe('/devices?customer_id=1')
  expect(screen.getByText('Ver historial').getAttribute('href')).toBe('/?customer_id=1')
})
