import React from 'react'
import {
  BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts'
import ChartCard from './ChartCard.jsx'
import { colors } from '../../constants/theme.js'

const RISK_COLORS = {
  get High()   { return colors.chartHigh   },
  get Medium() { return colors.chartMedium },
  get Low()    { return colors.chartLow    },
}

const ColorSwatch = ({ color, label }) => (
  <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
    <span style={{
      width: 10, height: 10, borderRadius: 2,
      background: color, display: 'inline-block',
    }} />
    {label}
  </span>
)

/**
 * Stacked bar chart of policy counts by state, coloured by risk level.
 *
 * Props:
 *   rows         — array of { state_code, high_count, medium_count, low_count }
 *   states       — sorted list of state codes for the filter dropdown
 *   filterValue  — currently selected state filter value
 *   onFilter     — (state: string) => void
 *   onNavigate   — (page, filters) => void  — called when a bar segment is clicked
 */
const getRiskColor = level => RISK_COLORS[level] ?? '#888780'

export default function StateBarChart({ rows, states, filterValue, onFilter, onNavigate }) {
  const data = rows.map(r => ({
    state:  r.state_code,
    High:   r.high_count,
    Medium: r.medium_count,
    Low:    r.low_count,
  }))

  const filterSelect = (
    <select
      value={filterValue}
      onChange={e => onFilter(e.target.value)}
      style={{
        border: '1px solid var(--color-border)', borderRadius: 8, padding: '4px 8px',
        fontSize: 12, color: 'var(--color-text-muted)', background: 'var(--color-surface)', cursor: 'pointer',
      }}
    >
      <option value="">All States</option>
      {states.map(s => <option key={s} value={s}>{s}</option>)}
    </select>
  )

  return (
    <ChartCard title="Policies by State & Risk Profile" headerRight={filterSelect}>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ top: 4, right: 8, left: -16, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,0,0,.05)" vertical={false} />
          <XAxis dataKey="state" tick={{ fontSize: 10 }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fontSize: 10 }} axisLine={false} tickLine={false} />
          <Tooltip />
          {['High', 'Medium', 'Low'].map((risk) => (
            <Bar
              key={risk}
              dataKey={risk}
              stackId="a"
              fill={RISK_COLORS[risk]}
              cursor="pointer"
              radius={risk === 'Low' ? [3, 3, 0, 0] : undefined}
              onClick={d => onNavigate('policies', { state: d.state, risk })}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>

      <div style={{ display: 'flex', gap: 14, marginTop: 6, fontSize: 11, color: 'var(--color-text-faint)' }}>
        {Object.entries(RISK_COLORS).map(([label, color]) => (
          <ColorSwatch key={label} color={color} label={label} />
        ))}
      </div>
    </ChartCard>
  )
}
