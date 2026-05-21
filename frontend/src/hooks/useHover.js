import { useState, useCallback } from 'react'

/**
 * Provides `hovered` state and `hoverProps` (onMouseEnter / onMouseLeave) for an element.
 * Replaces `e.currentTarget.style.X = Y` DOM mutation patterns with proper React state.
 *
 * Usage:
 *   const { hovered, hoverProps } = useHover()
 *   <button {...hoverProps} style={{ background: hovered ? '#0F6E56' : 'none' }}>…</button>
 */
export function useHover() {
  const [hovered, setHovered] = useState(false)
  const hoverProps = {
    onMouseEnter: useCallback(() => setHovered(true),  []),
    onMouseLeave: useCallback(() => setHovered(false), []),
  }
  return { hovered, hoverProps }
}
