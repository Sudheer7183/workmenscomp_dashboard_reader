import React from 'react'

/**
 * White panel card with optional titled header.
 * Layout from .section-card / .section-card-header in components.css.
 */
export default function SectionCard({ title, headerRight, children }) {
  return (
    <div className="section-card">
      {title && (
        <div className="section-card-header">
          <span>{title}</span>
          {headerRight}
        </div>
      )}
      {children}
    </div>
  )
}
