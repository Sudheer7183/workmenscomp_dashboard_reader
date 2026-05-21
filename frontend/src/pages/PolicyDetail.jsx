import React, { useState, useEffect } from 'react'
import { getPolicyDetail } from '../api/client.js'
import { Spinner, ErrorBanner, Breadcrumb, TabStrip } from '../components/ui/index.js'
import PolicyHeader        from '../components/policy-detail/PolicyHeader.jsx'
import PremiumVarianceTab  from '../components/policy-detail/tabs/PremiumVarianceTab.jsx'
import PayrollVarianceTab  from '../components/policy-detail/tabs/PayrollVarianceTab.jsx'
import ClassCodeVarianceTab from '../components/policy-detail/tabs/ClassCodeVarianceTab.jsx'
import PayrollReportsTab   from '../components/policy-detail/tabs/PayrollReportsTab.jsx'
import AIAnalysisTab       from '../components/policy-detail/tabs/AIAnalysisTab.jsx'

const TABS = [
  { id: 'premium-variance',    label: 'Premium Variance'     },
  { id: 'payroll-variance',    label: 'Payroll Variance'     },
  { id: 'class-code-variance', label: 'Class Code Variance'  },
  { id: 'payroll-reports',     label: 'Payroll Reports'      },
  { id: 'analysis',            label: 'AI Analysis'          },
]

const TAB_COMPONENTS = {
  'premium-variance':    PremiumVarianceTab,
  'payroll-variance':    PayrollVarianceTab,
  'class-code-variance': ClassCodeVarianceTab,
  'payroll-reports':     PayrollReportsTab,
  'analysis':            AIAnalysisTab,
}

export default function PolicyDetail({ policyId, onNavigate }) {
  const [header,    setHeader]    = useState(null)
  const [loading,   setLoading]   = useState(true)
  const [error,     setError]     = useState(null)
  const [activeTab, setActiveTab] = useState('premium-variance')

  useEffect(() => {
    setLoading(true); setError(null)
    getPolicyDetail(policyId)
      .then(setHeader)
      .catch(e => setError(e?.response?.data?.detail ?? 'Policy not found.'))
      .finally(() => setLoading(false))
  }, [policyId])

  if (loading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: 400, gap: 12 }}>
      <Spinner size={32} />
      <span style={{ color: 'var(--color-text-faint)', fontSize: 15 }}>Loading policy…</span>
    </div>
  )
  if (error) return (
    <div className="page-container">
      <ErrorBanner message={error} />
    </div>
  )

  const breadcrumbs = [
    { label: 'Dashboard',    onClick: () => onNavigate('dashboard') },
    { label: 'All Policies', onClick: () => onNavigate('policies')  },
    { label: header?.legal_name ?? policyId },
  ]

  const ActiveTabComponent = TAB_COMPONENTS[activeTab]

  return (
    <div className="page-container">
      <Breadcrumb crumbs={breadcrumbs} />
      <PolicyHeader header={header} />
      <TabStrip tabs={TABS} activeTab={activeTab} onChange={setActiveTab} />
      <ActiveTabComponent policyId={policyId} />
    </div>
  )
}
