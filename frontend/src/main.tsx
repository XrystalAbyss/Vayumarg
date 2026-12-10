import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

// Release-candidate recovery: a stale cached index.html can reference a
// fingerprinted chunk that a later `npm run build` has deleted. The browser then
// fails the dynamic import and the SPA mounts nothing (blank page). Reload once
// in that situation so the app self-heals without a manual cache clear.
;(function installChunkRecovery() {
  const KEY = 'vayumarg.chunk-reload-at'
  const COOLDOWN_MS = 5000
  let last = 0
  try {
    last = Number(window.sessionStorage.getItem(KEY) || '0')
  } catch {
    last = 0
  }

  const noteReload = () => {
    try {
      window.sessionStorage.setItem(KEY, String(Date.now()))
    } catch {
      /* storage unavailable - non-fatal */
    }
  }

  const mentionsModuleFailure = (text: string) =>
    text.indexOf('Failed to fetch dynamically imported module') !== -1 ||
    text.indexOf('Importing a module script failed') !== -1 ||
    text.indexOf('error loading dynamically imported module') !== -1

  window.addEventListener(
    'error',
    (event) => {
      const message = String(event && (event.message || (event.target as any)?.src) || '')
      const scriptTag = (event.target as HTMLElement | null)?.tagName === 'SCRIPT'
      if (!mentionsModuleFailure(message) && !scriptTag) return
      const now = Date.now()
      if (now - last < COOLDOWN_MS) return
      last = now
      noteReload()
      window.location.reload()
    },
    true,
  )

  window.addEventListener('unhandledrejection', (event) => {
    const reason = String((event && event.reason && (event.reason.message || event.reason)) || '')
    if (!mentionsModuleFailure(reason)) return
    const now = Date.now()
    if (now - last < COOLDOWN_MS) return
    last = now
    noteReload()
    window.location.reload()
  })
})()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
