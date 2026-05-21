import React from 'react'

/** AuditAI logo mark + wordmark displayed in the top-left of the nav bar. */
export default function NavBrand() {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexShrink: 0 }}>
      <div style={{
        width: 28, height: 28, background: 'var(--color-brand-teal)', borderRadius: 6,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
      }}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="#fff" aria-hidden="true">
          <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" />
        </svg>
      </div>
      <div style={{ lineHeight: 1.25 }}>
        <div style={{ color: 'var(--color-surface)', fontSize: 12, fontWeight: 600, letterSpacing: '.03em' }}>
          CARRIER PORTAL
        </div>
        <div style={{ color: 'var(--color-brand-teal-light)', fontSize: 10, fontWeight: 400 }}>
          Workers' Comp Audit AI
        </div>
      </div>
    </div>
  )
}
