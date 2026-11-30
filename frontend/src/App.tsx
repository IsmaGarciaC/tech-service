import { Navigate, Route, Routes } from 'react-router'

import { CustomersPage } from './features/customers/CustomersPage'
import { DevicesPage } from './features/devices/DevicesPage'
import { WorkOrdersPage } from './features/work-orders/WorkOrdersPage'
import { AppLayout } from './shared/components/AppLayout'

function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<WorkOrdersPage />} />
        <Route path="customers" element={<CustomersPage />} />
        <Route path="devices" element={<DevicesPage />} />
        <Route path="*" element={<Navigate replace to="/" />} />
      </Route>
    </Routes>
  )
}

export default App
