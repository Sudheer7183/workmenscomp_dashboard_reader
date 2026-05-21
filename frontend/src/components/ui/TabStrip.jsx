import React from 'react'

/**
 * Pill-style tab strip.
 * Uses .tab-strip, .tab-btn, .tab-btn--active from components.css.
 */
export default function TabStrip({ tabs, activeTab, onChange }) {
  return (
    <div role="tablist" className="tab-strip">
      {tabs.map(tab => (
        <button
          key={tab.id}
          role="tab"
          aria-selected={activeTab === tab.id}
          onClick={() => onChange(tab.id)}
          className={`tab-btn${activeTab === tab.id ? ' tab-btn--active' : ''}`}
        >
          {tab.label}
        </button>
      ))}
    </div>
  )
}
