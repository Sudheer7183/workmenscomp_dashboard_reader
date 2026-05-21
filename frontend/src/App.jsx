import React, { useState, useEffect } from 'react'
import Nav           from './components/Nav.jsx'
import CarrierBanner from './components/CarrierBanner.jsx'
import Dashboard     from './pages/Dashboard.jsx'
import PoliciesList  from './pages/PoliciesList.jsx'
import PolicyDetail  from './pages/PolicyDetail.jsx'
import { listCarriers } from './api/client.js'

const DEFAULT_CARRIER_ID = 1

export default function App() {
  const [page,        setPage]        = useState('dashboard')
  const [pageParams,  setPageParams]  = useState({})
  const [carrierId,   setCarrierId]   = useState(DEFAULT_CARRIER_ID)
  const [carrierName, setCarrierName] = useState('')

  useEffect(() => {
    listCarriers()
      .then(carriers => {
        if (carriers?.length > 0) {
          setCarrierId(carriers[0].carrier_id)
          setCarrierName(carriers[0].carrier_name)
        }
      })
      .catch(() => {
        setCarrierName('Markel Specialty')
      })
  }, [])

  function navigate(target, params = {}) {
    setPage(target)
    setPageParams(params)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div style={{ minHeight: '100vh', background: 'var(--color-bg)' }}>
      <Nav page={page} carrierId={carrierId} onNavigate={navigate} />
      <CarrierBanner name={carrierName} id={carrierId} />

      {page === 'dashboard'     && <Dashboard    carrierId={carrierId} onNavigate={navigate} />}
      {page === 'policies'      && <PoliciesList carrierId={carrierId} initialFilters={pageParams} onNavigate={navigate} />}
      {page === 'policy-detail' && <PolicyDetail policyId={pageParams.policyId} onNavigate={navigate} />}
    </div>
  )
}
