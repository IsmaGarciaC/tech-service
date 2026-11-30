import { NavLink, Outlet } from 'react-router'

const navigation = [
  { to: '/', label: 'Órdenes' },
  { to: '/customers', label: 'Clientes' },
  { to: '/devices', label: 'Equipos' },
]

export function AppLayout() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <NavLink className="brand" to="/" aria-label="TechService, inicio">
          <span aria-hidden="true" className="brand-mark">T</span>
          <span>TechService</span>
        </NavLink>
        <nav aria-label="Navegación principal">
          {navigation.map(({ to, label }) => (
            <NavLink
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
              end={to === '/'}
              key={to}
              to={to}
            >
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  )
}
