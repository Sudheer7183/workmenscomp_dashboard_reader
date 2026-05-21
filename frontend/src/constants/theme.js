/**
 * AuditAI — JS Design Token Bridge
 * ==================================
 * Maps CSS custom property names to their token strings for use in JS/JSX
 * contexts that cannot reference CSS variables directly (e.g. Recharts chart
 * fill props, inline style objects that depend on runtime logic).
 *
 * ⚠️  This file does NOT duplicate values.
 *     The authoritative definitions live in src/styles/tokens.css.
 *     If you change a colour, change it in tokens.css — not here.
 *
 * Usage:
 *   import { colors } from '../constants/theme.js'
 *   <Cell fill={colors.chartHigh} />          // Recharts can't use CSS vars
 *   style={{ color: colors.red }}             // runtime-conditional colours
 *
 * For static styles that don't need JS logic, use CSS classes instead.
 */

// ---------------------------------------------------------------------------
// Helper — reads a CSS custom property value from :root at runtime.
// Falls back to the literal string (useful in SSR / test environments).
// ---------------------------------------------------------------------------
function cssVar(name) {
  if (typeof window === 'undefined') return `var(${name})`
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

// ---------------------------------------------------------------------------
// Colour tokens — names mirror the CSS variable names in tokens.css.
// Values are resolved at runtime so a single CSS change propagates everywhere.
// ---------------------------------------------------------------------------
export const colors = {
  // Brand
  get navy()         { return cssVar('--color-brand-navy') },
  get teal()         { return cssVar('--color-brand-teal') },
  get tealDark()     { return cssVar('--color-brand-teal-dark') },
  get tealLight()    { return cssVar('--color-brand-teal-light') },

  // Surfaces
  get bg()           { return cssVar('--color-bg') },
  get surface()      { return cssVar('--color-surface') },
  get surfaceMuted() { return cssVar('--color-surface-muted') },

  // Borders
  get border()       { return cssVar('--color-border') },
  get borderLight()  { return cssVar('--color-border-light') },

  // Text
  get textPrimary()  { return cssVar('--color-text-primary') },
  get textFaint()    { return cssVar('--color-text-faint') },

  // Semantic
  get red()          { return cssVar('--color-red') },
  get green()        { return cssVar('--color-green') },
  get amber()        { return cssVar('--color-amber') },

  // Chart — most common JS consumer; Recharts fill= can't use CSS vars
  get chartHigh()    { return cssVar('--color-chart-high') },
  get chartMedium()  { return cssVar('--color-chart-medium') },
  get chartLow()     { return cssVar('--color-chart-low') },

  // Status — used by Badge.jsx and chart colour maps
  get statusActive()    { return cssVar('--color-status-active') },
  get statusInactive()  { return cssVar('--color-status-inactive') },
  get statusCancelled() { return cssVar('--color-status-cancelled') },
  get statusPending()   { return cssVar('--color-status-pending') },
}

// ---------------------------------------------------------------------------
// Typography tokens — for the rare case JS needs to set font values
// ---------------------------------------------------------------------------
export const font = {
  sans: 'var(--font-sans)',
  mono: 'var(--font-mono)',
}

// ---------------------------------------------------------------------------
// Spacing tokens — numeric pixel values for use in JS layout calculations
// ---------------------------------------------------------------------------
export const space = {
  1:  4,
  2:  8,
  3: 12,
  4: 16,
  5: 20,
  6: 24,
  8: 32,
}

// ---------------------------------------------------------------------------
// Border-radius tokens — used in inline style objects that need numeric values
// ---------------------------------------------------------------------------
export const radius = {
  xs:   4,
  sm:   6,
  md:   8,
  tab:  7,
  lg:  12,
  pill: 20,
}

// ---------------------------------------------------------------------------
// Shadow tokens
// ---------------------------------------------------------------------------
export const shadow = {
  card:     'var(--shadow-card)',
  dropdown: 'var(--shadow-dropdown)',
}
