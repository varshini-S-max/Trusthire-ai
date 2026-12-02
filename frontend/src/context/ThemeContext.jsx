import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

const KEY = 'trusthire-theme'
const Ctx = createContext(null)
const read = () => { try { const v = localStorage.getItem(KEY); return ['light', 'dark', 'system'].includes(v) ? v : 'system' } catch { return 'system' } }
const systemDark = () => typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches

export function ThemeProvider({ children }) {
  const [mode, setModeState] = useState(read)
  const [sysDark, setSysDark] = useState(systemDark)

  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)')
    const on = (e) => setSysDark(e.matches)
    mq.addEventListener('change', on)
    return () => mq.removeEventListener('change', on)
  }, [])

  const resolved = mode === 'system' ? (sysDark ? 'dark' : 'light') : mode

  useEffect(() => { document.documentElement.classList.toggle('dark', resolved === 'dark') }, [resolved])

  const setMode = useCallback((m) => {
    setModeState(m)
    try { localStorage.setItem(KEY, m) } catch { /* storage unavailable */ }
  }, [])

  const value = useMemo(() => ({ mode, resolved, setMode }), [mode, resolved, setMode])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export const useTheme = () => useContext(Ctx)
