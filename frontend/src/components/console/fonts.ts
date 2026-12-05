import { useEffect } from 'react'

// The app's faces (fonts.css), fetched as their own stylesheet before the first paint, so a reload never flashes the
// fallback faces first
let loading: Promise<unknown> | null = null

function loadFonts(): Promise<unknown> {
  loading ??= import('./fonts.css').catch((e) => {
    loading = null
    throw e
  })
  return loading
}

export async function fontsReady(): Promise<void> {
  await loadFonts().catch(() => {})
}

let kept = false

// Asks the offline worker to keep that stylesheet and its fonts, so the faces stay with the network off even when they
// were fetched before the worker took over the page (keep in step with public/sw.js)
export function useKeptFonts() {
  useEffect(() => {
    if (kept) return
    kept = true
    loadFonts().then(() => {
      if (!import.meta.env.PROD || !('serviceWorker' in navigator)) return
      return navigator.serviceWorker.ready.then((reg) => {
        const css = performance.getEntriesByType('resource').map((e) => new URL(e.name))
          .filter((u) => u.origin === location.origin && u.pathname.startsWith('/assets/') && u.pathname.endsWith('.css'))
        reg.active?.postMessage({ keep: css.map((u) => u.pathname) })
      })
    }).catch(() => {
      kept = false
    })
  }, [])
}
