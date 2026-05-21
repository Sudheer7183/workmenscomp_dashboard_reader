import React from 'react'
import Badge from '../ui/Badge.jsx'
import { fmtD, fmtDate } from '../../utils/formatters.js'

/** Single labelled field in the policy meta grid. */
function MetaItem({ label, value, valueStyle }) {
  return (
    <div>
      <label style={{
        fontSize: 10, fontWeight: 600, textTransform: 'uppercase',
        letterSpacing: '.05em', color: 'var(--color-text-placeholder)', display: 'block', marginBottom: 3,
      }}>
        {label}
      </label>
      <span style={{ fontSize: 13, color: 'var(--color-text-secondary)', fontWeight: 500, ...valueStyle }}>
        {value ?? '—'}
      </span>
    </div>
  )
}

/**
 * Policy detail header card: name / number / badges + 10-field meta grid.
 *
 * Props:
 *   header — PolicyDetailHeader object from /policies/{id}
 */
export default function PolicyHeader({ header }) {
  const state = header.multi_state ? 'Multi-State' : (header.primary_state ?? '—')

  return (
    <div style={{
      background: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 12,
      padding: 20,
      marginBottom: 16,
    }}>
      {/* Top row */}
      <div style={{
        display: 'flex', alignItems: 'flex-start',
        justifyContent: 'space-between', gap: 20, marginBottom: 16,
      }}>
        <div>
          <div style={{ fontSize: 18, fontWeight: 600, color: 'var(--color-text-primary)' }}>
            {header.legal_name}
          </div>
          {header.dba_name && (
            <div style={{ fontSize: 13, color: 'var(--color-text-faint)', marginTop: 1 }}>
              DBA: {header.dba_name}
            </div>
          )}
          <div style={{ fontFamily: "'DM Mono', monospace", fontSize: 13, color: 'var(--color-text-faint)', marginTop: 3 }}>
            {header.policy_number}
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0 }}>
          <Badge value={header.policy_status} />
          {header.risk_level && <Badge value={header.risk_level} />}
        </div>
      </div>

      {/* Meta grid — 4 columns, matching wireframe update page 4 */}
      <div style={{
        display: 'grid', gridTemplateColumns: 'repeat(4,1fr)',
        gap: 12, paddingTop: 16, borderTop: '1px solid var(--color-border-light)',
      }}>
        <MetaItem label="Effective Date"    value={fmtDate(header.effective_date)} />
        <MetaItem label="Expiration Date"   value={fmtDate(header.expiration_date)} />
        <MetaItem label="Cancellation Date" value={header.cancellation_date ? fmtDate(header.cancellation_date) : '—'} />
        <MetaItem label="Payment Frequency" value={header.payment_frequency} />

        <MetaItem label="State(s)"          value={state} />
        <MetaItem label="Carrier"           value={header.carrier_name} />
        <MetaItem label="Agency"            value={header.agency_name} />
        <MetaItem label="SPRS Enabled"      value={header.sprs_enabled ? 'Yes' : 'No'} />

        <MetaItem
          label="Policy Premium as Written"
          value={fmtD(header.premium_written)}
          valueStyle={{ fontSize: 15, fontWeight: 600, color: 'var(--color-brand-teal)' }}
        />
        <MetaItem
          label="Total Estimated Payroll"
          value={fmtD(header.est_payroll_total)}
          valueStyle={{ fontSize: 15, fontWeight: 600 }}
        />
      </div>
    </div>
  )
}
