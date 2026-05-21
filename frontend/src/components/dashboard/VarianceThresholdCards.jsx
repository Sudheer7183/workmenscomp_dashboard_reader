import React from 'react'
import { fmtNum, fmtCurrency } from '../../utils/formatters.js'
import { useHover } from '../../hooks/useHover.js'

/** A single Over or Under threshold card. */
function ThresholdCard({ variant, icon, count, amount, label, onView }) {
  const { hovered, hoverProps } = useHover()

  const isOver = variant === 'over'
  const containerStyle = isOver
    ? { background: 'var(--color-red-surface)', border: '1px solid var(--color-red-border)' }
    : { background: 'var(--color-green-surface)', border: '1px solid var(--color-green-border)' }
  const iconBg    = isOver ? 'var(--color-red-bg)' : 'var(--color-green-bg)'
  const countColor = isOver ? 'var(--color-red)' : 'var(--color-green)'

  return (
    <div style={{
      ...containerStyle,
      borderRadius: 12,
      padding: '16px 20px',
      display: 'flex',
      alignItems: 'center',
      gap: 16,
    }}>
      <div style={{
        width: 40, height: 40, borderRadius: 8,
        background: iconBg, display: 'flex',
        alignItems: 'center', justifyContent: 'center',
        fontSize: 20, flexShrink: 0,
      }}>
        {icon}
      </div>

      <div style={{ flex: 1 }}>
        <div style={{
          fontSize: 11, fontWeight: 600, letterSpacing: '.04em',
          textTransform: 'uppercase', color: 'var(--color-text-faint)', marginBottom: 4,
        }}>
          {label}
        </div>
        <div style={{ fontSize: 32, fontWeight: 700, lineHeight: 1, color: countColor }}>
          {fmtNum(count ?? 0)}
        </div>
        <div style={{ fontSize: 12, marginTop: 4, color: 'var(--color-text-faint)' }}>
          $ Variance: {fmtCurrency(amount)}
        </div>
      </div>

      <button
        onClick={onView}
        {...hoverProps}
        style={{
          background: hovered ? 'var(--color-brand-teal)' : 'var(--color-surface)',
          border: '1px solid var(--color-border)',
          color: hovered ? 'var(--color-surface)' : 'var(--color-text-muted)',
          fontFamily: 'inherit',
          fontSize: 11,
          padding: '6px 14px',
          borderRadius: 7,
          cursor: 'pointer',
          transition: 'all .15s',
          flexShrink: 0,
        }}
      >
        View →
      </button>
    </div>
  )
}

/**
 * Over / Under variance threshold summary cards.
 *
 * Props:
 *   data         — VarianceThresholdSummary from /dashboard/variance-threshold
 *   thresholdPct — integer, e.g. 30
 *   onNavigate   — (page, filters) => void
 */
export default function VarianceThresholdCards({ data, thresholdPct, onNavigate }) {
  return (
    <>
      <div style={{
        fontSize: 12, fontWeight: 600, color: 'var(--color-text-faint)',
        textTransform: 'uppercase', letterSpacing: '.06em', marginBottom: 10,
      }}>
        Target Variance Policies — {thresholdPct}% Threshold
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 20 }}>
        <ThresholdCard
          variant="over"
          icon="⚠️"
          count={data?.over_threshold_count}
          amount={data?.over_threshold_amount}
          label={`# of Policies Over ${thresholdPct}% Variance`}
          onView={() => onNavigate('policies', { risk: 'High' })}
        />
        <ThresholdCard
          variant="under"
          icon="✅"
          count={data?.under_threshold_count}
          amount={data?.under_threshold_amount}
          label={`# of Policies Under ${thresholdPct}% Variance`}
          onView={() => onNavigate('policies')}
        />
      </div>
    </>
  )
}
