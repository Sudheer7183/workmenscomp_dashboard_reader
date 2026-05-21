import React from 'react'

const RISK_CLASS = {
  High:   { background: 'var(--color-red-bg)',   color: 'var(--color-red-dark)'   },
  Medium: { background: 'var(--color-amber-bg)', color: 'var(--color-amber-dark)' },
  Low:    { background: 'var(--color-green-bg)', color: 'var(--color-green-dark)' },
}

function SearchDropdownItem({ hit, onSelect }) {
  const riskStyle = RISK_CLASS[hit.risk_level] ?? {}
  return (
    <div onClick={() => onSelect(hit)} className="search-result-item">
      <div>
        <div style={{ fontSize: 'var(--text-base)', fontWeight: 'var(--font-medium)', color: 'var(--color-text-secondary)' }}>
          {hit.legal_name}
        </div>
        <div className="policy-number" style={{ marginTop: 2 }}>
          {hit.policy_number}
        </div>
      </div>
      {hit.risk_level && (
        <span className="badge" style={{ fontSize: 'var(--text-label)', ...riskStyle }}>
          {hit.risk_level}
        </span>
      )}
    </div>
  )
}

export default function SearchDropdown({ results, onSelect }) {
  if (!results.length) return null
  return (
    <div style={{
      position: 'absolute', top: 'calc(100% + 6px)', left: 0, right: 0,
      background: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 'var(--radius-lg)',
      boxShadow: 'var(--shadow-dropdown)',
      zIndex: 'var(--z-dropdown)',
      overflow: 'hidden',
    }}>
      {results.map(hit => (
        <SearchDropdownItem key={hit.policy_id} hit={hit} onSelect={onSelect} />
      ))}
    </div>
  )
}
