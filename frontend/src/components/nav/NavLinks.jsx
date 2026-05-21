import React from 'react'
import { useHover } from '../../hooks/useHover.js'

const LINKS = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'policies',  label: 'Policies'  },
]

/** Individual nav link button with React-state hover. */
function NavLink({ id, label, active, onClick }) {
  const { hovered, hoverProps } = useHover()
  const isActive = active === id

  return (
    <button
      onClick={onClick}
      {...hoverProps}
      style={{
        background: isActive ? 'rgba(255,255,255,.12)' : hovered ? 'rgba(255,255,255,.08)' : 'none',
        border: 'none',
        color: isActive || hovered ? 'var(--color-surface)' : 'var(--color-text-placeholder)',
        fontFamily: 'inherit',
        fontSize: 13,
        padding: '6px 14px',
        borderRadius: 6,
        cursor: 'pointer',
        transition: 'all .15s',
      }}
    >
      {label}
    </button>
  )
}

/**
 * Navigation link group (Dashboard / Policies).
 *
 * Props:
 *   activePage   — current page key ('dashboard' | 'policies' | 'policy-detail')
 *   onNavigate   — (page: string) => void
 */
export default function NavLinks({ activePage, onNavigate }) {
  return (
    <div style={{ display: 'flex', gap: 4 }}>
      {LINKS.map(link => (
        <NavLink
          key={link.id}
          id={link.id}
          label={link.label}
          active={activePage}
          onClick={() => onNavigate(link.id)}
        />
      ))}
    </div>
  )
}
