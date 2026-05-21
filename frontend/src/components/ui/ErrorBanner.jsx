import React from 'react'

/** Inline error message banner. Uses .error-banner CSS class from components.css. */
export default function ErrorBanner({ message }) {
  return (
    <div role="alert" className="error-banner">
      <span aria-hidden="true">⚠️</span>
      {message}
    </div>
  )
}
