import React from 'react'
import NavBrand  from './nav/NavBrand.jsx'
import NavLinks  from './nav/NavLinks.jsx'
import SearchBar from './nav/SearchBar.jsx'

/**
 * Application top navigation bar.
 * Uses .nav-root CSS class from components.css for all structural styles.
 *
 * Props:
 *   page        — active page key
 *   carrierId   — current carrier scope (passed to SearchBar)
 *   onNavigate  — (page, params?) => void
 */
export default function Nav({ page, carrierId, onNavigate }) {
  function handleSearchSelect(hit) {
    onNavigate('policy-detail', { policyId: hit.policy_id })
  }

  return (
    <nav aria-label="Main navigation" className="nav-root">
      <NavBrand />
      <SearchBar carrierId={carrierId} onSelect={handleSearchSelect} />
      <NavLinks activePage={page} onNavigate={onNavigate} />

      <button style={{
        background:    'none',
        border:        '1px solid rgba(255,255,255,.15)',
        color:         'var(--color-text-placeholder)',
        padding:       '5px 12px',
        borderRadius:  'var(--radius-sm)',
        cursor:        'pointer',
        fontFamily:    'var(--font-sans)',
        fontSize:      'var(--text-sm)',
        display:       'flex',
        alignItems:    'center',
        gap:           5,
        marginLeft:    'auto',
        flexShrink:    0,
      }}>
        ↪ Sign out
      </button>
    </nav>
  )
}
