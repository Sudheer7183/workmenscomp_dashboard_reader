import React from 'react'

/**
 * Labelled metric tile used inside section card grids.
 * Base layout from .metric-tile / .metric-tile--small in components.css.
 * valueColor is runtime-dynamic so stays inline.
 */
export default function MetricTile({ label, value, valueColor, small = false }) {
  return (
    <div className={`metric-tile${small ? ' metric-tile--small' : ''}`}>
      <div className="metric-tile__label">{label}</div>
      <div className="metric-tile__value" style={{ color: valueColor ?? 'var(--color-text-primary)' }}>
        {value}
      </div>
    </div>
  )
}
