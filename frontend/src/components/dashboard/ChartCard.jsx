import React from 'react'

/**
 * White card container for dashboard charts.
 *
 * Props:
 *   title        — card heading string
 *   headerRight  — optional JSX placed in the top-right of the header (e.g. a filter select)
 *   children     — chart content
 */
export default function ChartCard({ title, headerRight, children }) {
  return (
    <div style={{
      background: 'var(--color-surface)',
      border: '1px solid var(--color-border)',
      borderRadius: 12,
      padding: 16,
    }}>
      <div style={{
        fontSize: 12,
        fontWeight: 600,
        color: 'var(--color-text-primary)',
        marginBottom: 12,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <span>{title}</span>
        {headerRight}
      </div>
      {children}
    </div>
  )
}
