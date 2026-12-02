import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Activity, Building2, FileSearch, ScanSearch, ShieldAlert, ShieldCheck } from 'lucide-react'
import { api } from '../lib/api.js'
import { fmtDate, palette } from '../lib/format.js'
import { useAuth } from '../context/AuthContext.jsx'
import { useTheme } from '../context/ThemeContext.jsx'
import { Banner, EmptyState, PageHeader, RiskBadge, Spinner } from '../components/ui.jsx'

const Stat = ({ icon: Icon, label, value, tone = 'text-accent' }) => (
  <div className="card p-4 sm:p-5">
    <div className="flex items-center justify-between text-sm text-muted">{label}<Icon size={18} className={tone} /></div>
    <div className="mt-2 font-display text-3xl font-extrabold">{value}</div>
  </div>
)

export default function Dashboard() {
  const { user } = useAuth()
  const { resolved } = useTheme()
  const p = palette(resolved)
  const [stats, setStats] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => { api.stats().then(setStats).catch((e) => setError(e.message)) }, [])
  if (error) return <Banner tone="error">{error}</Banner>
  if (!stats) return <Spinner />

  const donut = [['Low', p.low], ['Medium', p.medium], ['High', p.high]].map(([name, color]) => ({ name, color, value: stats.levels[name] }))
  const tip = { background: p.tip, border: `1px solid ${p.grid}`, borderRadius: 12, color: p.text, fontSize: 12 }

  return (
    <>
      <PageHeader title={`Hello, ${user.name.split(' ')[0]}`} subtitle="Your scan activity and the warning signs that show up most often."
        actions={<>
          <Link to="/company" className="btn-ghost"><Building2 size={16} /> Company check</Link>
          <Link to="/scan" className="btn-primary"><ScanSearch size={16} /> New scan</Link>
        </>} />

      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <Stat icon={FileSearch} label="Total scans" value={stats.total} />
        <Stat icon={Activity} label="Average risk score" value={stats.total ? stats.average_score : '–'} tone="text-medium" />
        <Stat icon={ShieldAlert} label="High risk" value={stats.levels.High} tone="text-high" />
        <Stat icon={ShieldCheck} label="Low risk" value={stats.levels.Low} tone="text-low" />
      </div>

      {stats.total === 0 ? (
        <div className="card mt-6">
          <EmptyState icon={FileSearch} title="No scans yet" text="Scan your first offer letter or recruiter message to see statistics and charts here. Try the files in the project’s samples folder."
            action={<Link to="/scan" className="btn-primary">Scan a document</Link>} />
        </div>
      ) : (
        <>
          <div className="mt-6 grid gap-4 lg:grid-cols-3">
            <div className="card p-5 lg:col-span-2">
              <h2 className="text-lg font-semibold">Scans in the last 14 days</h2>
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={stats.timeline} margin={{ left: -20, right: 8, top: 8 }}>
                    <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={p.accent} stopOpacity={0.35} /><stop offset="100%" stopColor={p.accent} stopOpacity={0} /></linearGradient></defs>
                    <CartesianGrid stroke={p.grid} strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="label" tick={{ fill: p.text, fontSize: 11 }} tickLine={false} axisLine={false} interval={1} />
                    <YAxis allowDecimals={false} tick={{ fill: p.text, fontSize: 11 }} tickLine={false} axisLine={false} />
                    <Tooltip contentStyle={tip} />
                    <Area type="monotone" dataKey="scans" name="Scans" stroke={p.accent} strokeWidth={2.5} fill="url(#g)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="card p-5">
              <h2 className="text-lg font-semibold">Risk distribution</h2>
              <div className="mt-2 h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={donut} dataKey="value" nameKey="name" innerRadius={52} outerRadius={80} paddingAngle={3} stroke="none">
                      {donut.map((d) => <Cell key={d.name} fill={d.color} />)}
                    </Pie>
                    <Tooltip contentStyle={tip} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <ul className="mt-2 flex justify-center gap-4 text-xs text-muted">
                {donut.map((d) => <li key={d.name} className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full" style={{ background: d.color }} />{d.name} {d.value}</li>)}
              </ul>
            </div>
          </div>

          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <div className="card p-5">
              <h2 className="text-lg font-semibold">Most common warning categories</h2>
              {stats.top_categories.length ? (
                <div className="mt-3 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={stats.top_categories} layout="vertical" margin={{ left: 10, right: 16 }}>
                      <CartesianGrid stroke={p.grid} strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" allowDecimals={false} tick={{ fill: p.text, fontSize: 11 }} tickLine={false} axisLine={false} />
                      <YAxis type="category" dataKey="category" width={130} tick={{ fill: p.text, fontSize: 11 }} tickLine={false} axisLine={false} />
                      <Tooltip contentStyle={tip} cursor={{ fill: p.grid, opacity: 0.3 }} />
                      <Bar dataKey="count" name="Scans" fill={p.accent} radius={[0, 6, 6, 0]} barSize={16} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : <p className="py-10 text-center text-sm text-muted">No warning signs recorded in your scans so far.</p>}
            </div>
            <div className="card p-5">
              <div className="flex items-center justify-between"><h2 className="text-lg font-semibold">Recent scans</h2><Link to="/history" className="text-sm font-medium text-accent">View all</Link></div>
              <ul className="mt-3 divide-y divide-line">
                {stats.recent.map((s) => (
                  <li key={s.id}>
                    <Link to={`/results/${s.id}`} className="flex items-center justify-between gap-3 py-3 hover:opacity-80">
                      <div className="min-w-0"><div className="truncate text-sm font-medium">{s.source_name}</div><div className="text-xs text-muted">{fmtDate(s.created_at)}{s.company ? ` · ${s.company}` : ''}</div></div>
                      <div className="flex shrink-0 items-center gap-2"><span className="font-display font-bold">{s.score}</span><RiskBadge level={s.level} /></div>
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </>
      )}
    </>
  )
}
