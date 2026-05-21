import React from 'react'
import SectionCard from '../../../ui/SectionCard.jsx'
import { fmtDate } from '../../../../utils/formatters.js'

const HEADERS = ['Check Date', 'Days Since Due', 'Notice Instance', 'Payroll Vendor', 'Payment Cycle', 'SPRS', 'Resolved']

function SprsTag({ enabled }) {
  return (
    <span style={{
      fontSize: 11,
      background: enabled ? 'var(--color-green-bg)' : 'var(--color-border-light)',
      color: enabled ? 'var(--color-green-dark)' : 'var(--color-text-muted)',
      padding: '2px 7px', borderRadius: 20,
    }}>
      {enabled ? 'Yes' : 'No'}
    </span>
  )
}

function ResolvedCell({ resolvedAt }) {
  return resolvedAt
    ? <span style={{ color: 'var(--color-brand-teal)', fontSize: 11 }}>✓ {fmtDate(resolvedAt)}</span>
    : <span style={{ color: 'var(--color-red)', fontSize: 11, fontWeight: 500 }}>Open</span>
}

/**
 * Late / Missing Payroll Reports table.
 *
 * Props:
 *   rows — array of MissingPayrollRow from the API
 */
export default function MissingPayrollTable({ rows }) {
  if (!rows?.length) return null

  return (
    <SectionCard title={`Late / Missing Payroll Reports (${rows.length})`}>
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
          <thead>
            <tr>
              {HEADERS.map(h => (
                <th key={h} className="table-th">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(m => (
              <tr key={m.mp_id} style={{ borderBottom: '1px solid var(--color-border-light)' }}>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-body)', whiteSpace: 'nowrap' }}>{fmtDate(m.check_date)}</td>
                <td style={{
                  padding: '8px 12px',
                  color: m.days_since_due > 30 ? 'var(--color-red)' : 'var(--color-text-muted)',
                  fontWeight: m.days_since_due > 30 ? 600 : 400,
                }}>
                  {m.days_since_due}
                </td>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-body)' }}>{m.notice_instance}</td>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-body)' }}>{m.payroll_vendor ?? '—'}</td>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-muted)' }}>{m.payment_cycle ?? '—'}</td>
                <td style={{ padding: '8px 12px' }}><SprsTag enabled={m.sprs_enabled} /></td>
                <td style={{ padding: '8px 12px' }}><ResolvedCell resolvedAt={m.resolved_at} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </SectionCard>
  )
}
