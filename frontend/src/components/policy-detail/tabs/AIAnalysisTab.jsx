import React, { useState, useEffect } from 'react'
import { getAIAnalysis } from '../../../api/client.js'
import SectionCard from '../../ui/SectionCard.jsx'
import Badge       from '../../ui/Badge.jsx'
import Spinner     from '../../ui/Spinner.jsx'
import ErrorBanner from '../../ui/ErrorBanner.jsx'
import { fmtDate } from '../../../utils/formatters.js'

export default function AIAnalysisTab({ policyId }) {
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)

  useEffect(() => {
    setLoading(true)
    getAIAnalysis(policyId)
      .then(setData)
      .catch(e => setError(e?.response?.data?.detail ?? 'Failed to load AI analysis.'))
      .finally(() => setLoading(false))
  }, [policyId])

  if (loading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '40px 24px', gap: 10 }}>
      <Spinner /><span style={{ color: 'var(--color-text-faint)', fontSize: 13 }}>Loading…</span>
    </div>
  )
  if (error) return <ErrorBanner message={error} />

  return (
    <SectionCard title="AI Analysis">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        {data?.status && <Badge value={data.status} />}
        {data?.generated_at && (
          <span style={{ fontSize: 11, color: 'var(--color-text-placeholder)' }}>
            Generated {fmtDate(data.generated_at)}
          </span>
        )}
      </div>

      {data?.narrative ? (
        <div style={{
          background: 'var(--color-surface-muted)',
          borderLeft: '3px solid var(--color-brand-teal)',
          borderRadius: '0 8px 8px 0',
          padding: '14px 16px',
        }}>
          <div style={{
            fontSize: 10, fontWeight: 600, textTransform: 'uppercase',
            letterSpacing: '.07em', color: 'var(--color-brand-teal)', marginBottom: 8,
          }}>
            AI Narrative
          </div>
          <div style={{ fontSize: 13, lineHeight: 1.7, color: 'var(--color-text-body)' }}>
            {data.narrative}
          </div>
        </div>
      ) : (
        <div style={{ textAlign: 'center', padding: '32px 24px', color: 'var(--color-text-faint)' }}>
          <div style={{ fontSize: 32, marginBottom: 12 }}>🤖</div>
          <div style={{ fontWeight: 500, color: 'var(--color-text-secondary)', marginBottom: 6 }}>
            Analysis not yet available
          </div>
          <div style={{ fontSize: 13 }}>
            AI analysis will appear here after the ingestion pipeline completes.
          </div>
        </div>
      )}
    </SectionCard>
  )
}
