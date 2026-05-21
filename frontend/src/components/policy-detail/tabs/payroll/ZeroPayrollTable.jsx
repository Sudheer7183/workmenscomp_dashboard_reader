import React from 'react'
import SectionCard from '../../../ui/SectionCard.jsx'
import { fmtDate } from '../../../../utils/formatters.js'

const HEADERS = ['Report Date', 'Zero Payroll Reason', 'Other Reason', 'Payroll Vendor', 'SPRS', 'Agency']

function SprsTag({ enabled }) {
  return (
    <span style={{
      fontSize: 11,
      background: enabled ? 'var(--color-green-bg)' : 'var(--color-border-light)',
      color: enabled ? 'var(--color-green-dark)' : 'var(--color-text-muted)',
      padding: '2px 7px',
      borderRadius: 20,
    }}>
      {enabled ? 'Yes' : 'No'}
    </span>
  )
}

/**
 * Zero Payroll submissions table.
 *
 * Props:
 *   rows — array of ZeroPayrollRow from the API
 */
export default function ZeroPayrollTable({ rows }) {
  if (!rows?.length) return null

  return (
    <SectionCard title={`Zero Payroll Submissions (${rows.length})`}>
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
            {rows.map(z => (
              <tr key={z.zp_id} style={{ borderBottom: '1px solid var(--color-border-light)' }}>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-body)', whiteSpace: 'nowrap' }}>{fmtDate(z.report_date)}</td>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-body)' }}>{z.zero_reason}</td>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-placeholder)' }}>{z.other_reason ?? '—'}</td>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-body)' }}>{z.payroll_vendor ?? '—'}</td>
                <td style={{ padding: '8px 12px' }}><SprsTag enabled={z.sprs_enabled} /></td>
                <td style={{ padding: '8px 12px', color: 'var(--color-text-placeholder)' }}>{z.agency_name ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </SectionCard>
  )
}
