import { Link } from 'react-router-dom'
import { Logo } from '../components/ui.jsx'

export default function NotFound() {
  return (
    <div className="grid min-h-screen place-items-center px-4 text-center">
      <div>
        <Logo className="mb-8" />
        <h1 className="text-5xl font-extrabold">404</h1>
        <p className="mt-2 text-muted">That page doesn’t exist.</p>
        <Link to="/" className="btn-primary mt-6">Go home</Link>
      </div>
    </div>
  )
}
