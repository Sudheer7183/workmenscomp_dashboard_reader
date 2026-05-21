import React, { useState, useEffect } from 'react'
import { getClassCodeVariance } from '../../../api/client.js'
import SectionCard from '../../ui/SectionCard.jsx'
import Spinner     from '../../ui/Spinner.jsx'
import ErrorBanner from '../../ui/ErrorBanner.jsx'
import { fmtAcct, fmtDate } from '../../../utils/formatters.js'

/**
 * Sticky table header cell for the class code table.
 * Defined at module level — not inside the render function — so it is
 * never recreated on every render.
 */
function ClassCodeTH({ children, right }) {
  return (
    <th
      className={`table-th table-th--sticky${right ? ' table-th--right' : ''}`}
      style={{ whiteSpace: 'pre-wrap', lineHeight: 1.3 }}
    >
      {children}
    </th>
  )
}

function ClassCodeRow({ row }) {
  const repOvUn   = parseFloat(row.reported_over_under)
  const classOvUn = parseFloat(row.classified_over_under)
  const repPctStr   = row.reported_pct   != null ? (parseFloat(row.reported_pct)   * 100).toFixed(2) + ' %' : 'N/A'
  const classPctStr = row.classified_pct != null ? (parseFloat(row.classified_pct) * 100).toFixed(2) + ' %' : 'N/A'

  const ovUnColor = (val) => val > 0 ? 'var(--color-green)' : val < 0 ? 'var(--color-red)' : 'var(--color-text-body)'

  return (
    <tr style={{ borderBottom: '1px solid var(--color-border-light)' }}>
      <td style={{ padding: '8px 12px', color: 'var(--color-text-body)' }}>{row.state_code}</td>
      <td style={{ padding: '8px 12px', fontFamily: "'DM Mono', monospace", fontWeight: 500, color: 'var(--color-brand-teal)' }}>
        {row.class_code}
      </td>
      <td style={{ padding: '8px 12px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
        {fmtAcct(row.est_payroll)}
      </td>
      <td style={{ padding: '8px 12px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
        {fmtAcct(row.actual_reported)}
      </td>
      <td style={{ padding: '8px 12px', textAlign: 'right', fontVariantNumeric: 'tabular-nums', color: ovUnColor(repOvUn), fontWeight: 500 }}>
        {repOvUn === 0 ? '$0' : fmtAcct(row.reported_over_under)}
      </td>
      <td style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--color-text-muted)' }}>
        {repPctStr}
      </td>
      <td style={{ padding: '8px 12px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
        {fmtAcct(row.actual_classified)}
      </td>
      <td style={{ padding: '8px 12px', textAlign: 'right', fontVariantNumeric: 'tabular-nums', color: ovUnColor(classOvUn), fontWeight: 500 }}>
        {classOvUn === 0 ? '$0' : fmtAcct(row.classified_over_under)}
      </td>
      <td style={{ padding: '8px 12px', textAlign: 'right', color: 'var(--color-text-muted)' }}>
        {classPctStr}
      </td>
    </tr>
  )
}

export default function ClassCodeVarianceTab({ policyId }) {
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)

  useEffect(() => {
    setLoading(true)
    getClassCodeVariance(policyId)
      .then(setData)
      .catch(e => setError(e?.response?.data?.detail ?? 'Failed to load class code variance.'))
      .finally(() => setLoading(false))
  }, [policyId])

  if (loading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '40px 24px', gap: 10 }}>
      <Spinner /><span style={{ color: 'var(--color-text-faint)', fontSize: 13 }}>Loading…</span>
    </div>
  )
  if (error) return <ErrorBanner message={error} />

  const rows = data?.rows ?? []
  const title = (
    <>
      Class Code Variance{' '}
      <span style={{ fontSize: 11, color: 'var(--color-text-placeholder)', fontWeight: 400 }}>— scrollable</span>
    </>
  )

  return (
    <SectionCard title={title}>
      <div style={{ border: '1px solid var(--color-border)', borderRadius: 8, overflow: 'hidden', maxHeight: 320, overflowY: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
          <thead>
            <tr>
              <ClassCodeTH>State</ClassCodeTH>
              <ClassCodeTH>Class Code</ClassCodeTH>
              <ClassCodeTH right>{"Estimated\nPayroll (YTD)"}</ClassCodeTH>
              <ClassCodeTH right>{"Actual Payroll\nAs Reported"}</ClassCodeTH>
              <ClassCodeTH right>{"Actual Reported\nOver (Under) Est."}</ClassCodeTH>
              <ClassCodeTH right>{"Actual Reported\n% of Est."}</ClassCodeTH>
              <ClassCodeTH right>{"Actual Payroll\nAs Classified"}</ClassCodeTH>
              <ClassCodeTH right>{"Actual Classified\nOver (Under) Est."}</ClassCodeTH>
              <ClassCodeTH right>{"Actual Classified\n% of Est."}</ClassCodeTH>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={9} style={{ padding: 24, textAlign: 'center', color: 'var(--color-text-placeholder)' }}>
                  No class code data available.
                </td>
              </tr>
            ) : (
              rows.map(row => <ClassCodeRow key={row.pvc_id} row={row} />)
            )}
          </tbody>
        </table>
      </div>
      {data?.as_of_date && (
        <div style={{ fontSize: 11, color: 'var(--color-text-placeholder)', marginTop: 10 }}>
          As of {fmtDate(data.as_of_date)}
        </div>
      )}
    </SectionCard>
  )
}
