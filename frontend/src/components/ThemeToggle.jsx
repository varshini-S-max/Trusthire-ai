import { Monitor, Moon, Sun } from 'lucide-react'
import { useTheme } from '../context/ThemeContext.jsx'

const OPTIONS = [['light', Sun, 'Light'], ['system', Monitor, 'System'], ['dark', Moon, 'Dark']]

export default function ThemeToggle({ showLabels = false }) {
  const { mode, setMode } = useTheme()
  return (
    <div role="radiogroup" aria-label="Theme" className="inline-flex rounded-xl border border-line bg-raised p-0.5">
      {OPTIONS.map(([key, Icon, label]) => (
        <button key={key} role="radio" aria-checked={mode === key} aria-label={`${label} theme`} title={`${label} theme`}
          onClick={() => setMode(key)}
          className={`flex items-center gap-1.5 rounded-[10px] px-2.5 py-1.5 text-xs font-medium transition ${mode === key ? 'bg-surface text-ink shadow-sm' : 'text-muted hover:text-ink'}`}>
          <Icon size={15} />{showLabels && label}
        </button>
      ))}
    </div>
  )
}
