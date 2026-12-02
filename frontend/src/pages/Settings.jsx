import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Monitor, Moon, Sun } from 'lucide-react'
import { api } from '../lib/api.js'
import { useAuth } from '../context/AuthContext.jsx'
import { useTheme } from '../context/ThemeContext.jsx'
import { Banner, Field, PageHeader } from '../components/ui.jsx'

const THEMES = [['light', Sun, 'Light', 'Bright surfaces'], ['dark', Moon, 'Dark', 'Easy on the eyes'], ['system', Monitor, 'System', 'Follow your device']]

function Card({ title, desc, children }) {
  return <section className="card p-5 sm:p-6"><h2 className="text-lg font-semibold">{title}</h2>{desc && <p className="mt-1 text-sm text-muted">{desc}</p>}<div className="mt-4">{children}</div></section>
}

export default function Settings() {
  const { user, setUser, logout } = useAuth()
  const { mode, setMode, resolved } = useTheme()
  const navigate = useNavigate()
  const [name, setName] = useState(user.name)
  const [pw, setPw] = useState({ current_password: '', new_password: '' })
  const [msg, setMsg] = useState({ profile: null, pw: null, data: null })
  const [health, setHealth] = useState(null)
  const note = (k, tone, text) => setMsg((m) => ({ ...m, [k]: { tone, text } }))

  useEffect(() => { api.health().then(setHealth).catch(() => {}) }, [])

  async function saveProfile(e) {
    e.preventDefault()
    try { const r = await api.updateProfile(name.trim()); setUser(r.user); note('profile', 'ok', 'Name updated.') } catch (err) { note('profile', 'error', err.message) }
  }
  async function savePassword(e) {
    e.preventDefault()
    try { await api.changePassword(pw); setPw({ current_password: '', new_password: '' }); note('pw', 'ok', 'Password changed.') } catch (err) { note('pw', 'error', err.message) }
  }
  async function clearHistory() {
    if (!window.confirm('Delete all of your scan history?')) return
    try { const r = await api.clearScans(); note('data', 'ok', `Deleted ${r.deleted} scan(s).`) } catch (err) { note('data', 'error', err.message) }
  }
  async function deleteAccount() {
    if (!window.confirm('Permanently delete your account and all scans? This cannot be undone.')) return
    try { await api.deleteAccount(); logout(); navigate('/') } catch (err) { note('data', 'error', err.message) }
  }
  const M = ({ k }) => msg[k] ? <Banner tone={msg[k].tone} className="mt-3">{msg[k].text}</Banner> : null

  return (
    <>
      <PageHeader title="Settings" subtitle="Appearance, account and data controls." />
      <div className="grid max-w-3xl gap-5">
        <Card title="Appearance" desc={`Your choice is saved on this device. Currently showing the ${resolved} theme.`}>
          <div role="radiogroup" aria-label="Theme" className="grid gap-3 sm:grid-cols-3">
            {THEMES.map(([k, Icon, label, d]) => (
              <button key={k} role="radio" aria-checked={mode === k} onClick={() => setMode(k)}
                className={`rounded-xl border p-4 text-left transition ${mode === k ? 'border-accent bg-accent/10' : 'border-line hover:bg-raised'}`}>
                <Icon size={20} className={mode === k ? 'text-accent' : 'text-muted'} />
                <div className="mt-2 font-semibold">{label}</div><div className="text-xs text-muted">{d}</div>
              </button>
            ))}
          </div>
        </Card>

        <Card title="Profile">
          <form onSubmit={saveProfile} className="grid gap-4 sm:grid-cols-2">
            <Field label="Full name"><input className="input" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} maxLength={80} /></Field>
            <Field label="Email"><input className="input opacity-70" value={user.email} readOnly /></Field>
            <div className="sm:col-span-2"><button className="btn-primary">Save changes</button><M k="profile" /></div>
          </form>
        </Card>

        <Card title="Password">
          <form onSubmit={savePassword} className="grid gap-4 sm:grid-cols-2">
            <Field label="Current password"><input className="input" type="password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} required autoComplete="current-password" /></Field>
            <Field label="New password" hint="At least 8 characters."><input className="input" type="password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} required minLength={8} autoComplete="new-password" /></Field>
            <div className="sm:col-span-2"><button className="btn-primary">Change password</button><M k="pw" /></div>
          </form>
        </Card>

        <Card title="Analysis engine" desc="Read-only information about the backend.">
          {health ? (
            <ul className="space-y-1.5 text-sm text-muted">
              <li>Rule-based analysis: <b className="text-ink">active</b></li>
              <li>ML model: <b className="text-ink">{health.ml.available ? `active (trained on ${health.ml.trained_on} examples)` : 'unavailable — rules only'}</b></li>
              <li>Live domain checks (DNS / registration age): <b className="text-ink">{health.live_checks_enabled ? 'enabled' : 'disabled'}</b></li>
              <li>Upload limit: <b className="text-ink">{health.max_upload_mb} MB</b></li>
            </ul>
          ) : <p className="text-sm text-muted">Backend not reachable.</p>}
        </Card>

        <Card title="Your data" desc="Uploaded files are not stored. Scan results and a text excerpt are kept in your account until you delete them.">
          <div className="flex flex-wrap gap-3">
            <button className="btn-ghost" onClick={clearHistory}>Clear scan history</button>
            <button className="btn-danger" onClick={deleteAccount}>Delete account</button>
          </div>
          <M k="data" />
        </Card>
      </div>
    </>
  )
}
