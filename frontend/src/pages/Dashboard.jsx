import React, { useState, useEffect, useCallback } from 'react'
import {
  getDashboardKPIs, getStatusDistribution, getRiskDistribution,
  getStateChart, getVarianceThreshold,
} from '../api/client.js'
import { KPICard, Spinner, ErrorBanner } from '../components/ui/index.js'
import StatusDonutChart         from '../components/dashboard/StatusDonutChart.jsx'
import RiskDonutChart           from '../components/dashboard/RiskDonutChart.jsx'
import StateBarChart            from '../components/dashboard/StateBarChart.jsx'
import VarianceThresholdCards   from '../components/dashboard/VarianceThresholdCards.jsx'
import { fmtCurrency, fmtV, fmtNum, fmtDate } from '../utils/formatters.js'
import { useHover } from '../hooks/useHover.js'

function ViewAllButton({ onClick }) {
  const { hovered, hoverProps } = useHover()
  return (
    <button
      onClick={onClick}
      {...hoverProps}
      style={{
        background: hovered ? 'var(--color-brand-teal)' : 'none',
        border: '1px solid var(--color-border)',
        color: hovered ? 'var(--color-surface)' : 'var(--color-brand-teal)',
        borderColor: hovered ? 'var(--color-brand-teal)' : 'var(--color-border)',
        fontFamily: 'inherit', fontSize: 12, fontWeight: 500,
        padding: '7px 16px', borderRadius: 8, cursor: 'pointer', transition: 'all .15s',
      }}
    >
      View All Policies →
    </button>
  )
}

export default function Dashboard({ carrierId, onNavigate }) {
  const [kpis,        setKpis]        = useState(null)
  const [statusDist,  setStatusDist]  = useState(null)
  const [riskDist,    setRiskDist]    = useState(null)
  const [stateData,   setStateData]   = useState(null)
  const [variance,    setVariance]    = useState(null)
  const [stateFilter, setStateFilter] = useState('')
  const [loading,     setLoading]     = useState(true)
  const [error,       setError]       = useState(null)

  const load = useCallback(async () => {
    setLoading(true); setError(null)
    try {
      const [k, s, r, st, v] = await Promise.all([
        getDashboardKPIs(carrierId),
        getStatusDistribution(carrierId),
        getRiskDistribution(carrierId),
        getStateChart(carrierId),
        getVarianceThreshold(carrierId),
      ])
      setKpis(k); setStatusDist(s); setRiskDist(r); setStateData(st); setVariance(v)
    } catch (e) {
      setError(e?.response?.data?.detail ?? 'Failed to load dashboard. Ensure the API is running.')
    } finally {
      setLoading(false)
    }
  }, [carrierId])

  useEffect(() => { load() }, [load])

  async function handleStateFilter(val) {
    setStateFilter(val)
    try {
      const st = await getStateChart(carrierId, val || null)
      setStateData(st)
    } catch { /* silently ignore filter errors */ }
  }

  if (loading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: 400, gap: 12 }}>
      <Spinner size={32} />
      <span style={{ color: 'var(--color-text-faint)', fontSize: 15 }}>Loading dashboard…</span>
    </div>
  )

  if (error) return (
    <div className="page-container">
      <ErrorBanner message={error} />
    </div>
  )

  const varNeg  = parseFloat(kpis?.total_variance_amount) < 0
  const varPct  = kpis?.total_est_premium_end && kpis?.total_variance_amount
    ? ((parseFloat(kpis.total_variance_amount) / parseFloat(kpis.total_est_premium_end)) * 100).toFixed(1)
    : null
  const thresholdPct = Math.round((variance?.threshold_pct ?? 0.3) * 100)

  return (
    <div className="page-container">

      {/* Page header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 }}>
        <div>
          <div style={{ fontSize: 20, fontWeight: 600, color: 'var(--color-text-primary)' }}>Policy Book Dashboard</div>
          <div style={{ fontSize: 12, color: 'var(--color-text-faint)', marginTop: 2 }}>
            Live audit data · {fmtNum(kpis?.total_policies)} policies loaded · Reference date: {fmtDate(new Date().toISOString())}
          </div>
        </div>
        <ViewAllButton onClick={() => onNavigate('policies')} />
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12, marginBottom: 20 }}>
        <KPICard label="Total Active Book Premium"
          value={fmtCurrency(kpis?.total_premium_written)}
          sub="Active & pending policies" />
        <KPICard label="Actual Earned Premium to Date"
          value={fmtCurrency(kpis?.total_actual_premium)}
          sub="Audit-confirmed actual" />
        <KPICard label="Est. Earned Premium to Date"
          value={fmtCurrency(kpis?.total_est_premium_end)}
          sub="Pro-rated estimated" />
        <KPICard
          label="Variance — Actual vs. Estimated"
          value={kpis?.total_variance_amount ? fmtV(kpis.total_variance_amount) : '—'}
          sub={varPct ? `${varPct}% of est. earned` : ''}
          valueColor={varNeg ? 'var(--color-red)' : 'var(--color-brand-teal)'}
        />
      </div>

      {/* Charts */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 2fr', gap: 12, marginBottom: 20 }}>
        <StatusDonutChart
          buckets={statusDist?.buckets ?? []}
          onNavigate={onNavigate}
        />
        <RiskDonutChart
          buckets={riskDist?.buckets ?? []}
          thresholdPct={thresholdPct}
          onNavigate={onNavigate}
        />
        <StateBarChart
          rows={stateData?.rows ?? []}
          states={(stateData?.rows ?? []).map(r => r.state_code)}
          filterValue={stateFilter}
          onFilter={handleStateFilter}
          onNavigate={onNavigate}
        />
      </div>

      {/* Variance Threshold Cards */}
      <VarianceThresholdCards
        data={variance}
        thresholdPct={thresholdPct}
        onNavigate={onNavigate}
      />
    </div>
  )
}
