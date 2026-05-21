import React from 'react'

/**
 * Sortable <th> cell.
 * Uses .table-th and .table-th--sticky from components.css.
 * Active column colour is runtime-dynamic so stays inline.
 */
export default function SortableHeader({ col, sortBy, sortOrder, onSort }) {
  const active = sortBy === col.key
  return (
    <th
      onClick={() => onSort(col.key)}
      className="table-th table-th--sticky"
      style={{
        textAlign:  col.align ?? 'left',
        color:      active ? 'var(--color-brand-teal)' : undefined,
        whiteSpace: 'pre-wrap',
        lineHeight: 1.3,
        cursor:     'pointer',
        userSelect: 'none',
        top:        0,
      }}
    >
      {col.label}
      <span style={{ marginLeft: 3, opacity: active ? 1 : 0.35, fontSize: 'var(--text-xs)' }}>
        {active ? (sortOrder === 'asc' ? ' ▲' : ' ▼') : ' ↕'}
      </span>
    </th>
  )
}
