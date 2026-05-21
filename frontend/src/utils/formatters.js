/**
 * AuditAI number and date formatters.
 * Pure functions — no React imports, no side effects.
 *
 * Naming conventions:
 *   fmtD   — accounting dollar: $1,234 / ($1,234) for negatives
 *   fmtV   — signed variance:   +$1,234 / −$1,234
 *   fmtPct — raw ratio → percentage string: 1.171 → "117.10%"
 *   fmtPctDelta — ratio → delta string:     1.171 → "+17.1%"
 *   fmtAcct — accounting number (no $):    -1234 → "(1,234)"
 */

/** Accounting dollar: $1,234 or ($1,234) for negatives. */
export function fmtD(v) {
  if (v == null) return '—'
  const n = parseFloat(v)
  if (isNaN(n)) return '—'
  const abs = Math.abs(Math.round(n))
  const s = '$' + abs.toLocaleString('en-US')
  return n < 0 ? `(${s})` : s
}

/** Signed variance: +$1,234 or −$1,234. */
export function fmtV(v) {
  if (v == null) return '—'
  const n = parseFloat(v)
  if (isNaN(n)) return '—'
  const abs = Math.abs(Math.round(n))
  const s = '$' + abs.toLocaleString('en-US')
  return n < 0 ? `−${s}` : `+${s}`
}

/** Full Intl.NumberFormat dollar: $1,234 with sign for negatives. */
export function fmtCurrency(v) {
  if (v == null) return '—'
  const n = parseFloat(v)
  if (isNaN(n)) return '—'
  return new Intl.NumberFormat('en-US', {
    style: 'currency', currency: 'USD', maximumFractionDigits: 0,
  }).format(n)
}

/** Compact dollar: −$1.6M / +$450K. */
export function fmtCompact(v) {
  if (v == null) return '—'
  const n = parseFloat(v)
  if (isNaN(n)) return '—'
  const abs = Math.abs(n)
  const sign = n < 0 ? '−' : ''
  if (abs >= 1_000_000) return `${sign}$${(abs / 1_000_000).toFixed(1)}M`
  if (abs >= 1_000)     return `${sign}$${(abs / 1_000).toFixed(0)}K`
  return `${sign}$${abs.toFixed(0)}`
}

/**
 * Raw ratio → percentage string.
 * variance_pct is stored as a ratio (1.171 = 117.1% of est.)
 * Display: "117.10%"
 */
export function fmtPct(v) {
  if (v == null) return '—'
  const n = parseFloat(v)
  if (isNaN(n)) return '—'
  return (n * 100).toFixed(2) + '%'
}

/**
 * Raw ratio → signed delta from 100%.
 * 1.171 → "+17.1%",  0.876 → "−12.4%"
 */
export function fmtPctDelta(v) {
  if (v == null) return '—'
  const n = parseFloat(v)
  if (isNaN(n)) return '—'
  const delta = (n - 1) * 100
  return `${delta >= 0 ? '+' : '−'}${Math.abs(delta).toFixed(1)}%`
}

/**
 * Accounting number without dollar sign — for class-code table cells.
 * -30078 → "(30,078)",  16979 → "16,979",  0 → "0"
 */
export function fmtAcct(v) {
  if (v == null) return '—'
  const n = parseFloat(v)
  if (isNaN(n)) return '—'
  if (n === 0) return '0'
  const abs = Math.abs(Math.round(n))
  const s = abs.toLocaleString('en-US')
  return n < 0 ? `(${s})` : s
}

/** Format a date string or ISO timestamp to M/D/YYYY. */
export function fmtDate(v) {
  if (!v) return '—'
  try {
    return new Date(v).toLocaleDateString('en-US', {
      month: 'numeric', day: 'numeric', year: 'numeric',
    })
  } catch {
    return String(v)
  }
}

/** Comma-separated integer. */
export function fmtNum(v) {
  if (v == null) return '—'
  return Number(v).toLocaleString('en-US')
}

/**
 * Return the CSS color to use for a variance ratio.
 * ratio >= 1 (at or above estimate) → green; ratio < 1 → red.
 */
export function varianceRatioColor(ratio, { green = '#16a34a', red = '#dc2626' } = {}) {
  if (ratio == null) return undefined
  return parseFloat(ratio) >= 1 ? green : red
}

/**
 * Return the CSS color for a signed dollar variance.
 * positive → green, negative → red, null → undefined.
 */
export function varianceAmountColor(amount, { green = '#16a34a', red = '#dc2626' } = {}) {
  if (amount == null) return undefined
  return parseFloat(amount) >= 0 ? green : red
}
