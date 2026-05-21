import React from 'react'
import { fmtNum } from '../../../../utils/formatters.js'

/** Single summary card in the payroll submission row. */
function SummaryCard({ label, value, valueColor }) {
  return (
    <div style={{ background: 'var(--color-surface-muted)', borderRadius: 8, padding: 12, textAlign: 'center' }}>
      <label style={{
        fontSize: 10, fontWeight: 600, textTransform: 'uppercase',
        letterSpacing: '.05em', color: 'var(--color-text-faint)', display: 'block', marginBottom: 6,
      }}>
        {label}
      </label>
      <div style={{ fontSize: 22, fontWeight: 700, color: valueColor ?? 'var(--color-text-primary)' }}>
        {value}
      </div>
    </div>
  )
}

/**
 * Four-card payroll submission summary row.
 *
 * Props:
 *   summary — PayrollSubmissionSummary from the API
 */
export default function SubmissionSummary({ summary }) {
  const rateColor =
    (summary?.submission_rate ?? 0) >= 80 ? 'var(--color-green)'
    : (summary?.submission_rate ?? 0) >= 50 ? 'var(--color-amber)'
    : 'var(--color-red)'

  const hasPayrolls = (summary?.payrolls_received ?? 0) > 0

  return (
    <>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 10, marginBottom: 12 }}>
        <SummaryCard
          label="Total Payrolls Expected"
          value={summary?.payrolls_expected != null ? fmtNum(summary.payrolls_expected) : '—'}
        />
        <SummaryCard
          label="Actual Payrolls Received"
          value={fmtNum(summary?.payrolls_received ?? 0)}
          valueColor="var(--color-brand-teal)"
        />
        <SummaryCard
          label="Missing Payrolls"
          value={fmtNum(summary?.missing_count ?? 0)}
          valueColor={(summary?.missing_count ?? 0) > 0 ? 'var(--color-red)' : 'var(--color-brand-teal)'}
        />
        <SummaryCard
          label="Submission Rate"
          value={summary?.submission_rate != null ? `${summary.submission_rate.toFixed(0)}%` : '—'}
          valueColor={rateColor}
        />
      </div>

      {!hasPayrolls && (
        <div style={{
          background: 'var(--color-red)',
          borderRadius: 8,
          padding: '12px 16px',
          textAlign: 'center',
          fontWeight: 600,
          color: 'var(--color-surface)',
          fontSize: 13,
        }}>
          No Payroll has been submitted
        </div>
      )}
    </>
  )
}
