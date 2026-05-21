import React from 'react'
import Badge from '../ui/Badge.jsx'
import { fmtD, fmtV, fmtPct, fmtDate, varianceRatioColor, varianceAmountColor } from '../../utils/formatters.js'

/**
 * Single row in the All Policies table.
 * - .policy-row        → hover background via CSS (no DOM mutation)
 * - .table-td          → standard cell padding + color
 * - .table-td--right   → right-align + tabular-nums
 * - .policy-number     → monospace teal underline
 * - .btn-primary       → Review button
 */
export default function PolicyTableRow({ row, onNavigate }) {
  const varAmtColor = varianceAmountColor(row.variance_amount)
  const varPctColor = varianceRatioColor(row.variance_pct)

  return (
    <tr
      className="policy-row"
      onClick={() => onNavigate('policy-detail', { policyId: row.policy_id })}
      style={{ cursor: 'pointer', borderBottom: '1px solid var(--color-border-light)' }}
    >
      {/* Policy # */}
      <td className="table-td">
        <span className="policy-number">{row.policy_number}</span>
      </td>

      {/* Insured Name */}
      <td className="table-td" style={{ maxWidth: 220 }}>
        <div
          className="truncate"
          style={{ fontWeight: 'var(--font-medium)', color: 'var(--color-text-secondary)' }}
          title={row.dba_name ? `${row.legal_name} DBA: ${row.dba_name}` : row.legal_name}
        >
          {row.legal_name}
        </div>
        {row.dba_name && (
          <div className="truncate" style={{ fontSize: 'var(--text-tag)', color: 'var(--color-text-placeholder)' }}>
            DBA: {row.dba_name}
          </div>
        )}
      </td>

      {/* State */}
      <td className="table-td">{row.primary_state ?? 'Multi'}</td>

      {/* Effective Date */}
      <td className="table-td" style={{ whiteSpace: 'nowrap' }}>{fmtDate(row.effective_date)}</td>

      {/* Status */}
      <td className="table-td"><Badge value={row.policy_status} /></td>

      {/* Numeric columns */}
      <td className="table-td table-td--right">{fmtD(row.premium_written)}</td>
      <td className="table-td table-td--right">{fmtD(row.actual_premium)}</td>
      <td className="table-td table-td--right">{fmtD(row.est_premium_end)}</td>

      {/* Variance $ */}
      <td className="table-td table-td--right" style={{ color: varAmtColor, fontWeight: varAmtColor ? 'var(--font-medium)' : undefined }}>
        {row.variance_amount != null ? fmtV(row.variance_amount) : '—'}
      </td>

      {/* Actual as % of Est. */}
      <td className="table-td table-td--right" style={{ color: varPctColor, fontWeight: varPctColor ? 'var(--font-medium)' : undefined }}>
        {row.variance_pct != null ? fmtPct(row.variance_pct) : '—'}
      </td>

      {/* Risk */}
      <td className="table-td">
        {row.risk_level
          ? <Badge value={row.risk_level} />
          : <span style={{ color: 'var(--color-text-placeholder)', fontSize: 'var(--text-sm)' }}>—</span>}
      </td>

      {/* Actions — sticky right */}
      <td className="table-td" style={{
        position: 'sticky', right: 0, background: 'inherit',
        borderLeft: '1px solid var(--color-border)', zIndex: 2,
      }}>
        <button
          className="btn-primary"
          onClick={e => { e.stopPropagation(); onNavigate('policy-detail', { policyId: row.policy_id }) }}
        >
          Review
        </button>
      </td>
    </tr>
  )
}
