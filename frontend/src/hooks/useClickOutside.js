import { useEffect } from 'react'

/**
 * Fires `callback` when a mousedown event occurs outside `ref`.
 * Replaces the pattern of `document.addEventListener('mousedown', ...)` inside components.
 *
 * @param {React.RefObject} ref       - The element whose outside clicks should trigger callback
 * @param {() => void}      callback  - Called when a click outside is detected
 */
export function useClickOutside(ref, callback) {
  useEffect(() => {
    function handleMouseDown(event) {
      if (ref.current && !ref.current.contains(event.target)) {
        callback()
      }
    }
    document.addEventListener('mousedown', handleMouseDown)
    return () => document.removeEventListener('mousedown', handleMouseDown)
  }, [ref, callback])
}
