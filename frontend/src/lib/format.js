export const fmtDate = (iso) => {
  try { return new Date(iso).toLocaleString(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) }
  catch { return iso }
}
export const fmtSize = (b) => (b > 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`)

export const LEVEL_TEXT = { Low: 'text-low', Medium: 'text-medium', High: 'text-high' }
export const LEVEL_BG = { Low: 'bg-low/15 text-low', Medium: 'bg-medium/15 text-medium', High: 'bg-high/15 text-high' }
export const SEVERITY_BG = {
  critical: 'bg-high/15 text-high', high: 'bg-high/10 text-high', medium: 'bg-medium/15 text-medium', low: 'bg-raised text-muted',
}

// Chart colours (SVG attributes cannot use CSS variables, so mirror the theme tokens here).
export const palette = (resolved) => resolved === 'dark'
  ? { accent: '#3cc4cf', low: '#4acf86', medium: '#f0b238', high: '#ff6b7d', grid: '#26344e', text: '#94a3b8', tip: '#111a2b' }
  : { accent: '#0e7c86', low: '#1f8552', medium: '#bd7600', high: '#cd344b', grid: '#dee3ea', text: '#5b687b', tip: '#ffffff' }

export const ACCEPT = '.pdf,.docx,.txt,.jpg,.jpeg,.png'
export const ALLOWED_EXT = ['pdf', 'docx', 'txt', 'jpg', 'jpeg', 'png']
