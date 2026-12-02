import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import ThemeToggle from '../components/ThemeToggle.jsx'
import { Banner, Field, Logo } from '../components/ui.jsx'

export default function Login() {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const loc = useLocation()
  const [mode, setMode] = useState('signin')
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to={loc.state?.from || '/dashboard'} replace />
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  async function submit(e) {
    e.preventDefault()
    setError('')
    if (mode === 'register' && form.password.length < 8) return setError('Password must be at least 8 characters.')
    setBusy(true)
    try {
      if (mode === 'signin') await login(form.email.trim(), form.password)
      else await register(form.name.trim(), form.email.trim(), form.password)
      navigate(loc.state?.from || '/dashboard', { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.1fr]">
      <div className="relative hidden flex-col justify-between bg-accent p-10 text-accent-ink lg:flex">
        <Logo className="!text-accent-ink" />
        <div>
          <h2 className="text-4xl font-extrabold leading-tight">Most job scams ask for one thing first: money.</h2>
          <p className="mt-4 max-w-md text-base opacity-90">TrustHire AI spots that — and the sender, link and wording tricks around it — before you pay, share an OTP or sign.</p>
        </div>
        <p className="text-sm opacity-80">A risk estimate, never a verdict. Verify offers with the company directly.</p>
      </div>

      <div className="flex flex-col px-4 py-6 sm:px-10">
        <div className="flex items-center justify-between lg:justify-end">
          <div className="lg:hidden"><Logo /></div>
          <ThemeToggle />
        </div>
        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-10">
          <h1 className="text-3xl font-bold">{mode === 'signin' ? 'Welcome back' : 'Create your account'}</h1>
          <p className="mt-1 text-sm text-muted">{mode === 'signin' ? 'Sign in to see your scans and dashboard.' : 'Your scan history stays private to your account.'}</p>

          <div role="tablist" className="mt-6 grid grid-cols-2 rounded-xl border border-line bg-raised p-0.5 text-sm font-medium">
            {[['signin', 'Sign in'], ['register', 'Create account']].map(([k, l]) => (
              <button key={k} role="tab" aria-selected={mode === k} onClick={() => { setMode(k); setError('') }}
                className={`rounded-[10px] py-2 transition ${mode === k ? 'bg-surface shadow-sm' : 'text-muted'}`}>{l}</button>
            ))}
          </div>

          <form onSubmit={submit} className="mt-6 space-y-4">
            {mode === 'register' && (
              <Field label="Full name"><input className="input" value={form.name} onChange={set('name')} required minLength={2} maxLength={80} autoComplete="name" /></Field>
            )}
            <Field label="Email"><input className="input" type="email" value={form.email} onChange={set('email')} required autoComplete="email" placeholder="you@college.edu" /></Field>
            <Field label="Password" hint={mode === 'register' ? 'At least 8 characters.' : undefined}>
              <input className="input" type="password" value={form.password} onChange={set('password')} required autoComplete={mode === 'signin' ? 'current-password' : 'new-password'} />
            </Field>
            {error && <Banner tone="error">{error}</Banner>}
            <button className="btn-primary w-full py-3" disabled={busy}>
              {busy && <Loader2 size={16} className="animate-spin" />} {mode === 'signin' ? 'Sign in' : 'Create account'}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-muted"><Link to="/" className="hover:text-ink">← Back to home</Link></p>
        </div>
      </div>
    </div>
  )
}
