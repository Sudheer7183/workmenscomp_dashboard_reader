import React from 'react'

/**
 * Animated SVG spinner.
 * The `spin` keyframe is defined once in index.css — never injected inline here.
 */
export default function Spinner({ size = 24, color = 'var(--color-brand-teal)' }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke={color}
      strokeWidth="2.5"
      strokeLinecap="round"
      style={{ animation: 'spin 0.7s linear infinite', flexShrink: 0 }}
      aria-label="Loading"
      role="status"
    >
      <circle cx="12" cy="12" r="10" opacity="0.15" />
      <path d="M12 2a10 10 0 0 1 10 10" />
    </svg>
  )
}
