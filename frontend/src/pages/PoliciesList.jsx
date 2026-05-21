import React, { useState, useEffect, useCallback, useRef } from 'react'
import { listPolicies } from '../api/client.js'
import { Spinner, ErrorBanner, Breadcrumb, Pagination } from '../components/ui/index.js'
import PolicyFilterBar from '../components/policies/PolicyFilterBar.jsx'
import SortableHeader  from '../components/policies/SortableHeader.jsx'
import PolicyTableRow  from '../components/policies/PolicyTableRow.jsx'

const PAGE_SIZE = 50

const COLUMNS = [
  { key: 'policy_number',  label: 'Policy #',                   align: 'left'  },
  { key: 'legal_name',     label: 'Insured Name',               align: 'left'  },
  { key: 'primary_state',  label: 'St.',                        align: 'left'  },
  { key: 'effective_date', label: 'Effective Date',             align: 'left'  },
  { key: 'policy_status',  label: 'Status',                     align: 'left'  },
  { key: 'premium_written',label: 'Policy Premium\nas Written', align: 'right' },
  { key: 'actual_premium', label: 'Actual Premium\nto Date',    align: 'right' },
  { key: 'est_premium_end',label: 'Est. Premium\nto End Date',  align: 'right' },
  { key: 'variance_amount',label: 'Variance $',                 align: 'right' },
  { key: 'variance_pct',   label: 'Actual as %\nof Est.',       align: 'right' },
  { key: 'risk_level',     label: 'Risk',                       align: 'left'  },
]

export default function PoliciesList({ carrierId, initialFilters = {}, onNavigate }) {
  const [items,     setItems]     = useState([])
  const [total,     setTotal]     = useState(0)
  const [loading,   setLoading]   = useState(true)
  const [error,     setError]     = useState(null)
  const [page,      setPage]      = useState(0)
  const [sortBy,    setSortBy]    = useState('policy_number')
  const [sortOrder, setSortOrder] = useState('asc')
  const [filters,   setFilters]   = useState({
    status: initialFilters.status ?? '',
    risk:   initialFilters.risk   ?? '',
    state:  initialFilters.state  ?? '',
    q:      '',
  })
  const debounceRef = useRef(null)

  const load = useCallback(async (overF, overP) => {
    setLoading(true); setError(null)
    const f = overF !== undefined ? overF : filters
    const p = overP !== undefined ? overP  : page
    try {
      const data = await listPolicies({
        limit:      PAGE_SIZE,
        offset:     p * PAGE_SIZE,
        sort_by:    sortBy,
        sort_order: sortOrder,
        ...(carrierId ? { carrier_id: carrierId } : {}),
        ...(f.status  ? { status: f.status }       : {}),
        ...(f.risk    ? { risk: f.risk }            : {}),
        ...(f.state   ? { state: f.state }          : {}),
        ...(f.q       ? { q: f.q }                 : {}),
      })
      setItems(data.items ?? [])
      setTotal(data.total ?? 0)
    } catch (e) {
      setError(e?.response?.data?.detail ?? 'Failed to load policies. Is the API running?')
    } finally {
      setLoading(false)
    }
  }, [filters, page, sortBy, sortOrder, carrierId])

  useEffect(() => { load() }, [load])

  function handleFilterChange(key, val) {
    const newF = { ...filters, [key]: val }
    setFilters(newF)
    setPage(0)
    if (key === 'q') {
      clearTimeout(debounceRef.current)
      debounceRef.current = setTimeout(() => load(newF, 0), 300)
    } else {
      load(newF, 0)
    }
  }

  function handleSort(col) {
    const newOrder = sortBy === col ? (sortOrder === 'asc' ? 'desc' : 'asc') : 'asc'
    setSortBy(col)
    setSortOrder(newOrder)
  }

  function handlePage(delta) {
    const np = page + delta
    if (np < 0 || np >= Math.ceil(total / PAGE_SIZE)) return
    setPage(np)
    load(undefined, np)
  }

  const breadcrumbs = [
    { label: '← Dashboard', onClick: () => onNavigate('dashboard') },
    { label: 'All Policies' },
  ]

  return (
    <div className="page-container">
      <Breadcrumb crumbs={breadcrumbs} />

      <div style={{ fontSize: 20, fontWeight: 600, color: 'var(--color-text-primary)', marginBottom: 16 }}>
        All Policies
      </div>

      <PolicyFilterBar
        filters={filters}
        total={total}
        page={page}
        pageSize={PAGE_SIZE}
        loading={loading}
        onChange={handleFilterChange}
      />

      {error && <div style={{ marginBottom: 12 }}><ErrorBanner message={error} /></div>}

      <div style={{ background: 'var(--color-surface)', border: '1px solid var(--color-border)', borderRadius: 12, overflow: 'hidden' }}>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: 1020 }}>
            <thead>
              <tr>
                {COLUMNS.map(col => (
                  <SortableHeader
                    key={col.key}
                    col={col}
                    sortBy={sortBy}
                    sortOrder={sortOrder}
                    onSort={handleSort}
                  />
                ))}
                <th style={{
                  background: 'var(--color-surface-muted)', padding: '10px 14px',
                  fontSize: 10, fontWeight: 600, letterSpacing: '.05em',
                  textTransform: 'uppercase', color: 'var(--color-text-faint)',
                  borderBottom: '1px solid var(--color-border)',
                  position: 'sticky', right: 0, zIndex: 5, borderLeft: '1px solid var(--color-border)',
                }}>
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={12} style={{ padding: 40, textAlign: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10 }}>
                      <Spinner /><span style={{ color: 'var(--color-text-faint)' }}>Loading…</span>
                    </div>
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={12} style={{ padding: 40, textAlign: 'center', color: 'var(--color-text-faint)', fontSize: 13 }}>
                    No policies match your filters.
                  </td>
                </tr>
              ) : (
                items.map(row => (
                  <PolicyTableRow key={row.policy_id} row={row} onNavigate={onNavigate} />
                ))
              )}
            </tbody>
          </table>
        </div>

        <Pagination
          page={page}
          totalPages={Math.ceil(total / PAGE_SIZE)}
          totalItems={total}
          onPage={handlePage}
        />
      </div>
    </div>
  )
}
