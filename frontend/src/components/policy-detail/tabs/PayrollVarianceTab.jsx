import React, { useState, useEffect } from 'react'
import { getPayrollVariance } from '../../../api/client.js'
import SectionCard from '../../ui/SectionCard.jsx'
import MetricTile  from '../../ui/MetricTile.jsx'
import Spinner     from '../../ui/Spinner.jsx'
import ErrorBanner from '../../ui/ErrorBanner.jsx'
import { fmtD, fmtV } from '../../../utils/formatters.js'

export default function PayrollVarianceTab({ policyId }) {
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)

  useEffect(() => {
    setLoading(true)
    getPayrollVariance(policyId)
      .then(setData)
      .catch(e => setError(e?.response?.data?.detail ?? 'Failed to load payroll variance.'))
      .finally(() => setLoading(false))
  }, [policyId])

  if (loading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '40px 24px', gap: 10 }}>
      <Spinner /><span style={{ color: 'var(--color-text-faint)', fontSize: 13 }}>Loading…</span>
    </div>
  )
  if (error) return <ErrorBanner message={error} />

  const repOvUn   = data?.reported_over_under   != null ? parseFloat(data.reported_over_under)   : null
  const classOvUn = data?.classified_over_under != null ? parseFloat(data.classified_over_under) : null
  // Percentages stored as ratios; display as raw % (185.97%)
  const repPct    = data?.reported_pct   != null ? (parseFloat(data.reported_pct)   * 100).toFixed(2) + '%' : '—'
  const classPct  = data?.classified_pct != null ? (parseFloat(data.classified_pct) * 100).toFixed(2) + '%' : '—'
  const repPctColor   = data?.reported_pct   != null ? (parseFloat(data.reported_pct)   >= 1 ? 'var(--color-brand-teal)' : 'var(--color-red)') : undefined
  const classPctColor = data?.classified_pct != null ? (parseFloat(data.classified_pct) >= 1 ? 'var(--color-brand-teal)' : 'var(--color-red)') : undefined

  return (
    <SectionCard title="Payroll Variance">
      {/* 7-column grid — exact layout from wireframe update page 4 */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7,1fr)', gap: 8 }}>
        <MetricTile small label="Estimated Payroll"
          value={fmtD(data?.est_payroll)} />
        <MetricTile small label="Actual Payroll As Reported"
          value={fmtD(data?.actual_payroll_reported)} />
        <MetricTile small label="Actual Reported Over (Under) Est."
          value={repOvUn !== null ? fmtV(repOvUn) : '—'}
          valueColor={repOvUn !== null ? (repOvUn >= 0 ? 'var(--color-brand-teal)' : 'var(--color-red)') : undefined} />
        <MetricTile small label="Actual Reported % of Est."
          value={repPct} valueColor={repPctColor} />
        <MetricTile small label="Actual Payroll as Classified"
          value={fmtD(data?.actual_payroll_classified)} />
        <MetricTile small label="Actual Classified Over (Under) Est."
          value={classOvUn !== null ? fmtV(classOvUn) : '—'}
          valueColor={classOvUn !== null ? (classOvUn >= 0 ? 'var(--color-brand-teal)' : 'var(--color-red)') : undefined} />
        <MetricTile small label="Actual Classified % of Est."
          value={classPct} valueColor={classPctColor} />
      </div>
    </SectionCard>
  )
}
