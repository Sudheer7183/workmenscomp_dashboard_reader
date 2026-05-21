import React from 'react'

/**
 * Navigation breadcrumb trail.
 * Uses .breadcrumb, .breadcrumb__link, .breadcrumb__sep, .breadcrumb__current
 * from components.css — no inline style objects.
 */
export default function Breadcrumb({ crumbs }) {
  return (
    <nav aria-label="Breadcrumb" className="breadcrumb">
      {crumbs.map((crumb, i) => {
        const isLast = i === crumbs.length - 1
        return (
          <React.Fragment key={i}>
            {i > 0 && <span aria-hidden="true" className="breadcrumb__sep">/</span>}
            {isLast
              ? <span className="breadcrumb__current" aria-current="page">{crumb.label}</span>
              : <button className="breadcrumb__link" onClick={crumb.onClick}>{crumb.label}</button>
            }
          </React.Fragment>
        )
      })}
    </nav>
  )
}
