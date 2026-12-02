import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, tokenStore } from '../lib/api.js'

const Ctx = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!tokenStore.get())

  useEffect(() => {
    if (!tokenStore.get()) return
    api.me().then((r) => setUser(r.user)).catch(() => tokenStore.clear()).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    const out = () => setUser(null)
    window.addEventListener('trusthire:logout', out)
    return () => window.removeEventListener('trusthire:logout', out)
  }, [])

  const accept = (r) => { tokenStore.set(r.token); setUser(r.user); return r.user }
  const login = useCallback(async (email, password) => accept(await api.login({ email, password })), [])
  const register = useCallback(async (name, email, password) => accept(await api.register({ name, email, password })), [])
  const logout = useCallback(() => { tokenStore.clear(); setUser(null) }, [])

  const value = useMemo(() => ({ user, setUser, loading, login, register, logout }), [user, loading, login, register, logout])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export const useAuth = () => useContext(Ctx)
