import React from 'react'
import { fmtNum } from '../../utils/formatters.js'

const FILTER_DEFS = [
  { id: 'status', label: 'STATUS', options: ['Active','Inactive','Cancelled','Pending Cancellation'] },
  { id: 'risk',   label: 'RISK',   options: ['High','Medium','Low'] },
  { id: 'state',  label: 'STATE',  options: ['CA','TX','FL','NY','PA','IL','OH','GA','NC','AZ','HI','Multi'] },
]

/**
 * Combined search + filter bar.
 * - .filter-select → dropdown styles from components.css
 * - .label-caps    → "STATUS" / "RISK" / "STATE" labels
 * CSS variables used for all remaining inline values.
 */
export default function PolicyFilterBar({ filters, total, page, pageSize, loading, onChange }) {
  return (
    <div style={{
      background:    'var(--color-surface)',
      border:        '1px solid var(--color-border)',
      borderRadius:  'var(--radius-lg)',
      padding:       '8px 14px',
      display:       'flex',
      alignItems:    'center',
      gap:           'var(--space-2)',
      marginBottom:  'var(--space-4)',
    }}>
      {/* Search icon */}
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none"
        stroke="var(--color-text-placeholder)" strokeWidth="2.5" style={{ flexShrink: 0 }} aria-hidden="true">
        <circle cx="11" cy="11" r="8" />
        <line x1="21" y1="21" x2="16.65" y2="16.65" />
      </svg>

      <input
        type="search"
        value={filters.q}
        onChange={e => onChange('q', e.target.value)}
        placeholder="Search by policy #, insured name…"
        aria-label="Search policies"
        style={{
          border: 'none', outline: 'none',
          fontFamily: 'var(--font-sans)',
          fontSize:   'var(--text-base)',
          color:      'var(--color-text-primary)',
          background: 'none',
          flex: 1, minWidth: 0,
        }}
      />

      {/* Divider */}
      <div style={{ width: 1, height: 20, background: 'var(--color-border)', flexShrink: 0 }} />

      {FILTER_DEFS.map(f => (
        <div key={f.id} className="flex-center" style={{ gap: 6, flexShrink: 0 }}>
          <label htmlFor={`filter-${f.id}`} className="label-caps" style={{ whiteSpace: 'nowrap' }}>
            {f.label}
          </label>
          <select
            id={`filter-${f.id}`}
            value={filters[f.id]}
            onChange={e => onChange(f.id, e.target.value)}
            className="filter-select"
          >
            <option value="">All</option>
            {f.options.map(o => <option key={o} value={o}>{o}</option>)}
          </select>
        </div>
      ))}

      <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-faint)', whiteSpace: 'nowrap', flexShrink: 0, marginLeft: 4 }}>
        {loading
          ? '…'
          : `${fmtNum(Math.min((page + 1) * pageSize, total))} of ${fmtNum(total)} policies`}
      </div>
    </div>
  )
}
