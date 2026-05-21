import React from 'react'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts'
import { fmtNum } from '../../utils/formatters.js'
import { colors } from '../../constants/theme.js'
import ChartCard   from './ChartCard.jsx'
import ChartLegend from './ChartLegend.jsx'

const STATUS_COLORS = {
  Active:               'var(--color-brand-teal)',
  Inactive:             '#888780',
  Cancelled:            '#a32d2d',
  'Pending Cancellation':'#ba7517',
}

// StatusDonutChart.jsx
const getStatusColor = status => STATUS_COLORS[status] ?? '#888780'

// RiskDonutChart.jsx  
const getRiskColor = level => RISK_COLORS[level] ?? '#888780'
/**
 * Policy Status distribution donut chart.
 *
 * Props:
 *   buckets    — array of { status, count } from /dashboard/status-distribution
 *   onNavigate — (page, filters) => void — called when a segment or legend row is clicked
 */
export default function StatusDonutChart({ buckets, onNavigate }) {
  const data = buckets.map(b => ({
    name:  b.status,
    value: b.count,
    color: getStatusColor(b.status),
  }))

  return (
    <ChartCard title="Policy Status Distribution">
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
                onClick={() => onNavigate('policies', { status: entry.name })}
              />
            ))}
          </Pie>
          <Tooltip formatter={(v, n) => [fmtNum(v), n]} />
        </PieChart>
      </ResponsiveContainer>

      <ChartLegend
        items={data}
        onItemClick={label => onNavigate('policies', { status: label })}
      />
    </ChartCard>
  )
}
