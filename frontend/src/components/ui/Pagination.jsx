import React from 'react'
import { fmtNum } from '../../utils/formatters.js'

/**
 * Prev / Next pagination bar.
 * Uses .pagination from components.css; button styles from .btn-outline-nav.
 */
export default function Pagination({ page, totalPages, totalItems, onPage }) {
  if (totalPages <= 1) return null

  const prevDisabled = page === 0
  const nextDisabled = page >= totalPages - 1

  return (
    <div className="pagination">
      <span>Page {page + 1} of {totalPages} · {fmtNum(totalItems)} results</span>
      <div className="flex-center gap-2">
        <button
          onClick={() => onPage(-1)}
          disabled={prevDisabled}
          className="btn-outline-nav"
          aria-label="Previous page"
        >
          ← Prev
        </button>
        <button
          onClick={() => onPage(1)}
          disabled={nextDisabled}
          className="btn-outline-nav"
          aria-label="Next page"
        >
          Next →
        </button>
      </div>
    </div>
  )
}
