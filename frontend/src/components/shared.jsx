/**
 * @deprecated — do not import from here in new code.
 *
 * Canonical locations:
 *   UI primitives  →  from './ui/index.js'
 *   Formatters     →  from '../utils/formatters.js'
 *   Hooks          →  from '../hooks/useHover.js' or useClickOutside.js
 *
 * This re-export shim exists only so that any stale import of shared.jsx
 * continues to resolve during a codebase migration. Remove it once all
 * consumers have been updated to import from canonical paths.
 */
export { default as Badge }       from './ui/Badge.jsx'
export { default as Spinner }     from './ui/Spinner.jsx'
export { default as ErrorBanner } from './ui/ErrorBanner.jsx'
export { default as KPICard }     from './ui/KPICard.jsx'
export { default as SectionCard } from './ui/SectionCard.jsx'
export { default as MetricTile }  from './ui/MetricTile.jsx'

export {
  fmtD,
  fmtV,
  fmtCurrency,
  fmtPct,
  fmtPctDelta,
  fmtAcct,
  fmtDate,
  fmtNum,
} from '../utils/formatters.js'
