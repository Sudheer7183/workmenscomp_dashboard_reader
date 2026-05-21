import React from 'react'

/**
 * Thin contextual banner displayed below the nav bar showing the active carrier.
 * Only renders when a carrier name is available.
 *
 * Props:
 *   name — carrier display name (string | null)
 *   id   — carrier_id (number)
 */
export default function CarrierBanner({ name, id }) {
  if (!name) return null

  return (
    <div
      role="status"
      aria-label={`Active carrier: ${name}`}
      style={{
        background: 'var(--color-brand-teal)',
        color: 'var(--color-surface)',
        fontSize: 11,
        fontWeight: 500,
        letterSpacing: '.04em',
        textAlign: 'center',
        padding: '4px 0',
      }}
    >
      {name} &mdash; Carrier ID {id}
    </div>
  )
}
