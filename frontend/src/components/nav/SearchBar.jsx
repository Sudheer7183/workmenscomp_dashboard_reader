import React, { useState, useRef, useCallback } from 'react'
import { globalSearch } from '../../api/client.js'
import { useClickOutside } from '../../hooks/useClickOutside.js'
import SearchDropdown from './SearchDropdown.jsx'
import Spinner from '../ui/Spinner.jsx'

/**
 * Global policy search bar with debounced API autocomplete.
 *
 * Props:
 *   carrierId   — scopes the search to one carrier (optional)
 *   onSelect    — (hit: SearchHit) => void  — called when the user picks a result
 */
export default function SearchBar({ carrierId, onSelect }) {
  const [query,        setQuery]        = useState('')
  const [results,      setResults]      = useState([])
  const [showDropdown, setShowDropdown] = useState(false)
  const [isSearching,  setIsSearching]  = useState(false)

  const wrapRef    = useRef(null)
  const debounceRef = useRef(null)

  useClickOutside(wrapRef, useCallback(() => setShowDropdown(false), []))

  function handleChange(value) {
    setQuery(value)
    clearTimeout(debounceRef.current)

    if (value.length < 2) {
      setResults([])
      setShowDropdown(false)
      return
    }

    debounceRef.current = setTimeout(async () => {
      setIsSearching(true)
      try {
        const data = await globalSearch(value, carrierId)
        setResults(data.results ?? [])
        setShowDropdown(true)
      } catch {
        setResults([])
      } finally {
        setIsSearching(false)
      }
    }, 280)
  }

  function handleSelect(hit) {
    setShowDropdown(false)
    setQuery('')
    onSelect(hit)
  }

  return (
    <div
      ref={wrapRef}
      style={{ position: 'relative', flex: 1, maxWidth: 380, margin: '0 16px' }}
    >
      {/* Input wrapper */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: 8,
        background: 'rgba(255,255,255,0.08)',
        border: '1px solid rgba(255,255,255,0.12)',
        borderRadius: 8,
        padding: '6px 12px',
      }}>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
          stroke="#94a3b8" strokeWidth="2.5" aria-hidden="true">
          <circle cx="11" cy="11" r="8" />
          <line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>

        <input
          type="search"
          value={query}
          onChange={e => handleChange(e.target.value)}
          placeholder="Search policy # or policyholder…"
          aria-label="Search policies"
          style={{
            background: 'none',
            border: 'none',
            outline: 'none',
            color: 'var(--color-surface)',
            fontSize: 13,
            width: '100%',
            fontFamily: 'inherit',
          }}
        />

        {isSearching && <Spinner size={14} color="#94a3b8" />}
      </div>

      {showDropdown && (
        <SearchDropdown results={results} onSelect={handleSelect} />
      )}
    </div>
  )
}
