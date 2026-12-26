import { useState } from 'react'
import { Activity, ArrowRight, Database, ShieldCheck, Workflow } from 'lucide-react'
import { api, failure, session } from '../services/api'
import { B, values } from '../components/shared'
export function Brand() {
  return (
    <div className="brand">
      <img width="34" src="/mark.svg" alt="" />
      DataSentinel
    </div>
  )
}
export function Login({ onLogin }: { onLogin: (v: any) => void }) {
  const [signup, toggle] = useState(false),
    [error, set] = useState(''),
    [loading, busy] = useState(false)
  return (
    <main className="login">
      <div className="story">
        <Brand />
        <div>
          <span className="eyebrow">
            <Activity size={16} /> DATA OBSERVABILITY
          </span>
          <h1>
            See the health of
            <br />
            every pipeline.
          </h1>
          <p>Trace quality issues from the first failed check to a verified recovery.</p>
        </div>
        <div className="graphic" aria-hidden="true">
          <svg viewBox="0 0 540 180">
            <defs>
              <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
                <circle cx="2" cy="2" r="1" fill="#456292" />
              </pattern>
            </defs>
            <rect width="540" height="180" fill="url(#dots)" />
            {[30, 90, 150].map((y, i) => (
              <g key={y}>
                <path
                  d={'M65 90 C165 90 120 ' + y + ' 215 ' + y + ' H325 C420 ' + y + ' 380 90 475 90'}
                  stroke={['#448aff', '#2dd4bf', '#85a8ef'][i]}
                  fill="none"
                  strokeWidth={2}
                />
                <circle cx={215 + i * 58} cy={y} r="5" fill="#5eead4" />
              </g>
            ))}
          </svg>
          <Database />
          <Workflow />
          <ShieldCheck />
        </div>
        <small>DataSentinel &nbsp; / &nbsp; Engineering workspace</small>
      </div>
      <div className="entry">
        <form
          onSubmit={async (e) => {
            e.preventDefault()
            busy(true)
            try {
              onLogin(
                session(
                  (await api.post('/auth/' + (signup ? 'register' : 'login'), values(e.currentTarget)))
                    .data,
                ),
              )
            } catch (err) {
              set(failure(err))
            } finally {
              busy(false)
            }
          }}
        >
          <img width="42" src="/mark.svg" alt="DataSentinel" />
          <h2>{signup ? 'Create a workspace' : 'Welcome back'}</h2>
          <p>
            {signup ? 'Start monitoring your first dataset.' : 'Sign in to your DataSentinel workspace.'}
          </p>
          {signup && (
            <>
              <label>
                Name
                <input name="name" autoComplete="name" required />
              </label>
              <label>
                Organization
                <input name="organization" minLength={2} required />
              </label>
            </>
          )}
          <label>
            Email address
            <input
              name="email"
              type="email"
              autoComplete="email"
              required
              placeholder="you@company.com"
            />
          </label>
          <label>
            Password
            <input
              name="password"
              autoComplete={signup ? 'new-password' : 'current-password'}
              type="password"
              required
              minLength={10}
              placeholder="At least 10 characters"
            />
          </label>
          {error && <div role="alert">{error}</div>}
          <B disabled={loading}>
            {signup ? 'Create account' : 'Sign in'}
            <ArrowRight size={17} />
          </B>
          <p>
            {signup ? 'Already have an account?' : 'New to DataSentinel?'}{' '}
            <button
              className="link"
              type="button"
              onClick={() => {
                set('')
                toggle(!signup)
              }}
            >
              {signup ? 'Sign in' : 'Create account'}
            </button>
          </p>
        </form>
      </div>
    </main>
  )
}
