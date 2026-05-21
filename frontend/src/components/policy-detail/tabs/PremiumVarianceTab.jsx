import React, { useState, useEffect } from 'react'
import { getPremiumVariance } from '../../../api/client.js'
import SectionCard  from '../../ui/SectionCard.jsx'
import MetricTile   from '../../ui/MetricTile.jsx'
import Spinner      from '../../ui/Spinner.jsx'
import ErrorBanner  from '../../ui/ErrorBanner.jsx'
import { fmtD, fmtV, fmtDate } from '../../../utils/formatters.js'

export default function PremiumVarianceTab({ policyId }) {
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)

  useEffect(() => {
    setLoading(true)
    getPremiumVariance(policyId)
      .then(setData)
      .catch(e => setError(e?.response?.data?.detail ?? 'Failed to load premium variance.'))
      .finally(() => setLoading(false))
  }, [policyId])

  if (loading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '40px 24px', gap: 10 }}>
      <Spinner /><span style={{ color: 'var(--color-text-faint)', fontSize: 13 }}>Loading…</span>
    </div>
  )
  if (error) return <ErrorBanner message={error} />

  // variance_pct is stored as a ratio: 1.171 = 117.1% of est.
  const rawPct  = data?.variance_pct != null ? parseFloat(data.variance_pct) * 100 : null
  const pctGood = rawPct !== null && rawPct >= 100
  const varAmt  = data?.variance_amount != null ? parseFloat(data.variance_amount) : null

  return (
    <SectionCard title="Premium Variance">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12, marginBottom: 16 }}>
        <MetricTile label="Actual Premium to Date"
          value={fmtD(data?.actual_premium)} />
        <MetricTile label="Est Premium to End Date"
          value={fmtD(data?.est_premium_end)} />
        <MetricTile
          label="Variance $"
          value={varAmt !== null ? fmtV(varAmt) : '—'}
          valueColor={varAmt !== null ? (varAmt >= 0 ? 'var(--color-brand-teal)' : 'var(--color-red)') : undefined}
        />
        <MetricTile
          label="Actual Premium as % of Est Premium End Date"
          value={rawPct !== null ? `${rawPct.toFixed(2)}%` : '—'}
          valueColor={pctGood ? 'var(--color-brand-teal)' : 'var(--color-red)'}
        />
      </div>
      <div style={{ fontSize: 11, color: 'var(--color-text-placeholder)' }}>
        As of {fmtDate(data?.as_of_date)} · Run {data?.ingestion_run_id ?? '—'}
      </div>
    </SectionCard>
  )
}
