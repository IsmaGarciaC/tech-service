// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { DevicesPage } from './DevicesPage'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })
it('creates a device for the selected customer and links to order creation', async () => {
  const device = { id: 3, customer_id: 1, device_type: 'Laptop', brand: null, model: null, serial_number: null }
  const mock = vi.fn((url: string, options?: RequestInit) => Promise.resolve(new Response(JSON.stringify(options?.method === 'POST' ? device : url.includes('/customers') ? [{ id: 1, name: 'Ana', phone: '123' }] : url.includes('customer_id=1') && mock.mock.calls.some(call => call[1]?.method === 'POST') ? [device] : []))))
  vi.stubGlobal('fetch', mock)
  render(<MemoryRouter initialEntries={['/devices?customer_id=1']}><DevicesPage /></MemoryRouter>)
  await screen.findByText('No hay equipos para mostrar.')
  fireEvent.change(screen.getByLabelText('Tipo de equipo'), { target: { value: 'Laptop' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar equipo' }))
  await waitFor(() => expect(mock).toHaveBeenCalledWith('/api/v1/devices', expect.objectContaining({ method: 'POST' })))
  const posted = mock.mock.calls.find(call => call[1]?.method === 'POST')
  expect(JSON.parse(String(posted?.[1]?.body))).toEqual({ customer_id: 1, device_type: 'Laptop', brand: null, model: null, serial_number: null })
  expect((await screen.findByText('Crear orden')).getAttribute('href')).toBe('/?device_id=3')
})
