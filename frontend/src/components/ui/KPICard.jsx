import React from 'react'

/**
 * Dashboard KPI summary card.
 * Base layout from .kpi-card in components.css (background, border, radius, hover shadow).
 * Value colour is runtime-dynamic so stays inline.
 */
export default function KPICard({ label, value, sub, valueColor }) {
  return (
    <div className="kpi-card">
      <div className="label-caps" style={{ letterSpacing: 'var(--tracking-wider)', marginBottom: 'var(--space-2)' }}>
        {label}
      </div>
      <div className="tabular-nums" style={{
        fontSize:   'var(--text-3xl)',
        fontWeight: 'var(--font-semibold)',
        color:      valueColor ?? 'var(--color-text-primary)',
      }}>
        {value}
      </div>
      {sub && (
        <div style={{ fontSize: 'var(--text-tag)', color: 'var(--color-text-placeholder)', marginTop: 'var(--space-1)' }}>
          {sub}
        </div>
      )}
    </div>
  )
}
