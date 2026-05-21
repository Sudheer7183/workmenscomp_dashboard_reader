import React from 'react'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts'
import { fmtNum } from '../../utils/formatters.js'
import { colors } from '../../constants/theme.js'
import ChartCard   from './ChartCard.jsx'
import ChartLegend from './ChartLegend.jsx'

const RISK_COLORS = {
  Low:    'var(--color-brand-teal)',
  Medium: '#ef9f27',
  High:   '#e24b4a',
}

/**
 * Policy Risk Distribution donut chart.
 *
 * Props:
 *   buckets      — array of { risk_level, count } from /dashboard/risk-distribution
 *   thresholdPct — integer (e.g. 30) used in the risk legend footnote
 *   onNavigate   — (page, filters) => void
 */
const getRiskColor = level => RISK_COLORS[level] ?? '#888780'

export default function RiskDonutChart({ buckets, thresholdPct, onNavigate }) {
  const data = buckets.map(b => ({
    name:  b.risk_level,
    value: b.count,
    color: getRiskColor(b.risk_level),
  }))

  return (
    <ChartCard title="Policy Risk Distribution">
      <ResponsiveContainer width="100%" height={160}>
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            cx="50%"
            cy="50%"
            innerRadius={50}
            outerRadius={72}
            paddingAngle={2}
          >
            {data.map((entry, i) => (
              <Cell
                key={i}
                fill={entry.color}
                cursor="pointer"
                onClick={() => onNavigate('policies', { risk: entry.name })}
              />
            ))}
          </Pie>
          <Tooltip formatter={(v, n) => [fmtNum(v), n]} />
        </PieChart>
      </ResponsiveContainer>

      <ChartLegend
        items={data}
        onItemClick={label => onNavigate('policies', { risk: label })}
      />

      <div style={{ fontSize: 10, color: 'var(--color-text-placeholder)', marginTop: 8, lineHeight: 1.6 }}>
        <strong style={{ color: 'var(--color-red)' }}>High</strong>
        {' '}— &gt;{thresholdPct}% variance AND missing payrolls<br />
        <strong style={{ color: 'var(--color-amber)' }}>Medium</strong>
        {' '}— Either condition<br />
        <strong style={{ color: 'var(--color-brand-teal)' }}>Low</strong>
        {' '}— Neither condition
      </div>
    </ChartCard>
  )
}
