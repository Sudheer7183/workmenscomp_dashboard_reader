import React from 'react'

const STATUS_VARIANTS = new Set(['Active', 'Inactive', 'Cancelled', 'Pending Cancellation'])

// CSS class names mirror .badge--{variant} rules in components.css
const VARIANT_CLASS = {
  Active:               'badge--active',
  Inactive:             'badge--inactive',
  Cancelled:            'badge--cancelled',
  'Pending Cancellation':'badge--pending',
  Low:                  'badge--low',
  Medium:               'badge--medium',
  High:                 'badge--high',
  // Ingestion run statuses reuse semantic colours
  ready:           'badge--active',
  complete:        'badge--active',
  generating:      'badge--pending',
  pending:         'badge--pending',
  not_available:   'badge--inactive',
  failed:          'badge--cancelled',
}

/**
 * Inline status / risk / run-status badge chip.
 * Uses CSS classes from components.css — no inline style objects.
 */
export default function Badge({ value }) {
  const variantClass = VARIANT_CLASS[value] ?? 'badge--inactive'
  const isStatus     = STATUS_VARIANTS.has(value)

  return (
    <span className={`badge ${variantClass}`}>
      {isStatus && <span className="sr-only">Status: </span>}
      {isStatus && <span aria-hidden="true" style={{ fontSize: 7 }}>●</span>}
      {value}
    </span>
  )
}
