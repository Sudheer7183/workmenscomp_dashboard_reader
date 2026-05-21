import React from 'react'
import { fmtNum } from '../../utils/formatters.js'

/**
 * Clickable legend row used below donut charts.
 * Hover background managed via CSS class `.legend-row`, not DOM mutation.
 *
 * Props:
 *   color    — swatch hex
 *   label    — text label
 *   count    — numeric value to display on the right
 *   onClick  — () => void
 */
function LegendRow({ color, label, count, onClick }) {
  return (
    <div
      onClick={onClick}
      className="legend-row"
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        fontSize: 11,
        color: 'var(--color-text-muted)',
        cursor: 'pointer',
        padding: '3px 6px',
        borderRadius: 4,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <div style={{
          width: 8, height: 8, borderRadius: 2,
          background: color, flexShrink: 0,
        }} />
        {label}
      </div>
      <span style={{ fontWeight: 500, color: 'var(--color-text-primary)' }}>
        {fmtNum(count)}
      </span>
    </div>
  )
}

/**
 * Legend list for a donut chart.
 *
 * Props:
 *   items    — array of { color, label, value }
 *   onItemClick — (label: string) => void
 */
export default function ChartLegend({ items, onItemClick }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 2, marginTop: 4 }}>
      {items.map((item, i) => (
        <LegendRow
          key={i}
          color={item.color}
          label={item.label}
          count={item.value}
          onClick={() => onItemClick?.(item.label)}
        />
      ))}
    </div>
  )
}
