import React, { useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, NavLink, useLocation, useNavigate, Link } from 'react-router-dom'
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query'
import { io } from 'socket.io-client'
import {
  LayoutDashboard,
  Database,
  Table2,
  Workflow,
  ShieldCheck,
  ListChecks,
  ChartNoAxesCombined,
  Network,
  Activity,
  TriangleAlert,
  Sparkles,
  ScrollText,
  Files,
  Gauge,
  Settings as Cog,
  Bell,
  Menu,
  Search,
  Sun,
  Moon,
  LogOut,
  RefreshCw,
  Upload,
} from 'lucide-react'
import { api, session, refresh, access, failure } from './services/api'
import { Login, Brand } from './pages/Login'
import { Overview } from './pages/Overview'
import { Data, Pipelines, Rules, Quality } from './pages/Data'
import { Reports, Settings, Benchmarks, Incidents } from './pages/Operations'
import { Console, Panel, Table, B, date } from './components/shared'
import './style.css'
const client = new QueryClient({ defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: true } } })
const nav = [
  ['overview', 'Overview', LayoutDashboard],
  ['sources', 'Data Sources', Database],
  ['datasets', 'Datasets', Table2],
  ['pipelines', 'Pipelines', Workflow],
  ['quality', 'Data Quality', ShieldCheck],
  ['rules', 'Validation Rules', ListChecks],
  ['profiling', 'Data Profiling', ChartNoAxesCombined],
  ['schema', 'Schema Monitoring', Network],
  ['anomalies', 'Anomaly Detection', Activity],
  ['incidents', 'Incidents', TriangleAlert],
  ['investigation', 'AI Investigation', Sparkles],
  ['logs', 'Operational Logs', ScrollText],
  ['reports', 'Reports', Files],
  ['benchmarks', 'Benchmarks', Gauge],
  ['settings', 'Settings', Cog],
] as const
function App() {
  const [user, setUser] = useState<any>()
  useEffect(() => {
    refresh().then(setUser)
    window.addEventListener('expired', () => {
      client.clear()
      setUser(null)
    })
  }, [])
  if (user === undefined) return <div className="skeleton" />
  if (!user) return <Login onLogin={setUser} />
  return (
    <Workspace
      user={user}
      logout={async () => {
        await api.post('/auth/logout')
        session(null)
        client.clear()
        setUser(null)
      }}
    />
  )
}
function Workspace({ user, logout }: any) {
  const page = useLocation().pathname.slice(1) || 'overview',
    navigate = useNavigate()
  const [theme, toggle] = useState(localStorage.theme === 'dark'),
    [alerts, open] = useState(false),
    [drawer, menu] = useState(false),
    [search, find] = useState(''),
    [days, range] = useState(30),
    [selected, set] = useState(''),
    [incident, focus] = useState(''),
    [toast, say] = useState('')
  const admin = user.role === 'ADMIN',
    write = user.role !== 'VIEWER'
  const query = useQuery({
    queryKey: ['overview'],
    queryFn: async () => (await api.get('/overview')).data,
    refetchInterval: 5000,
  })
  const { data: members = [] } = useQuery({
    queryKey: ['members'],
    queryFn: async () => (await api.get('/users')).data,
  })
  useEffect(() => {
    const socket = io({ auth: (cb) => cb({ token: access() }) })
    socket.on('changed', () => client.invalidateQueries())
    socket.on('connect', () => client.invalidateQueries())
    return () => {
      socket.disconnect()
    }
  }, [])
  useEffect(() => {
    if (toast) {
      const id = setTimeout(() => say(''), 4000)
      return () => clearTimeout(id)
    }
  }, [toast])
  const summary = query.data
  const filter = (rows: any[]) =>
    rows.filter((r) => !search || JSON.stringify(r).toLowerCase().includes(search.toLowerCase()))
  const recent = (s: string) =>
    !days || Date.now() - Date.parse(s.endsWith('Z') ? s : s + 'Z') <= days * 86400000
  const runs = filter(
    (summary?.runs || []).filter((r: any) => r.kind !== 'INVESTIGATE' && recent(r.created_at)),
  )
  const issues = filter((summary?.incidents || []).filter((r: any) => recent(r.createdAt)))
  const issue = issues.find((i) => i.id === incident) || issues[0]
  const jobId = (runs.find((r) => r.id === selected) || runs[0])?.id
  const { data: job } = useQuery({
    queryKey: ['job', jobId],
    enabled: !!jobId,
    queryFn: async () => (await api.get('/jobs/' + jobId)).data,
    refetchInterval: (q) => (['QUEUED', 'RUNNING'].includes(q.state.data?.status) ? 1500 : false),
  })
  if (!summary)
    return query.error ? (
      <main role="alert">
        {failure(query.error)} <button onClick={() => query.refetch()}>Retry</button>
      </main>
    ) : (
      <div className="skeleton" />
    )
  function select(id: string, path?: string) {
    set(id)
    if (path) {
      find('')
      navigate('/' + path)
    }
  }
  function pick(id: string, path?: string) {
    focus(id)
    if (path) {
      find('')
      navigate('/' + path)
    }
  }
  async function act(work: () => Promise<any>, message: string, after?: (v: any) => void) {
    try {
      const response = await work()
      await client.invalidateQueries()
      say(message)
      after?.(response?.data)
    } catch (err) {
      say(failure(err))
    }
  }
  const runJob = (id: string, retry?: string) =>
    act(
      () =>
        retry
          ? api.post('/jobs/' + retry + '/retry')
          : api.post(
              '/jobs',
              { pipeline_id: id },
              { headers: { 'Idempotency-Key': crypto.randomUUID() } },
            ),
      'Run queued',
      (v) => select(v.id, 'pipelines'),
    )
  const generate = (kind: string, runId?: string) =>
    act(
      () => api.post('/reports', { kind, runId: runId || undefined }),
      'Report ready',
      () => navigate('/reports'),
    )
  const screens: Record<string, React.ReactNode> = {
    overview: <Overview />,
    sources: <Data source />,
    datasets: <Data />,
    pipelines: <Pipelines />,
    rules: <Rules />,
    incidents: <Incidents />,
    investigation: <Incidents ai />,
    reports: <Reports />,
    settings: <Settings />,
    benchmarks: <Benchmarks />,
    logs: (
      <Panel title="Audit trail">
        <Table
          rows={filter(summary.logs)}
          fields={{
            Action: 'action',
            Actor: 'actor',
            Correlation: 'correlation',
            Time: (r) => date(r.createdAt),
          }}
        />
      </Panel>
    ),
  }
  const title = nav.find(([id]) => id === page)?.[1]
  const count = summary.incidents.filter((i: any) => i.activeKey).length
  return (
    <Console.Provider
      value={{
        summary,
        admin,
        write,
        user,
        job,
        jobId,
        select,
        issues,
        issue,
        pick,
        runs,
        act,
        members,
        filter,
        runJob,
        generate,
      }}
    >
      <div className={'shell ' + (theme ? 'dark' : '')}>
        {drawer && (
          <button className="scrim" aria-label="Close navigation" onClick={() => menu(false)} />
        )}
        <aside className={drawer ? 'show' : ''}>
          <Brand />
          <nav>
            {nav.map(([id, label, Icon], i) => (
              <React.Fragment key={id}>
                {[0, 4, 9, 12].includes(i) && (
                  <small>
                    {{ 0: 'Workspace', 4: 'Data health', 9: 'Operations', 12: 'Insights' }[i]}
                  </small>
                )}
                <NavLink
                  to={'/' + id}
                  className={page === id ? 'chosen' : ''}
                  onClick={() => {
                    menu(false)
                    find('')
                  }}
                >
                  <Icon size={17} />
                  {label}
                  {id === 'incidents' && count > 0 && <em>{count}</em>}
                </NavLink>
              </React.Fragment>
            ))}
          </nav>
          <div className="identity">
            <Link to="/settings">
              <span>{user.name[0]}</span>
              <div>
                {user.name}
                <small>{user.role}</small>
              </div>
            </Link>
            <button title="Sign out" onClick={logout}>
              <LogOut size={17} />
            </button>
          </div>
        </aside>
        <main>
          <div className="top">
            <button className="mobile" aria-label="Menu" onClick={() => menu(true)}>
              <Menu />
            </button>
            <label className="search">
              <Search size={18} />
              <input
                type="search"
                placeholder="Search pipelines, incidents, datasets…"
                value={search}
                onChange={(e) => find(e.target.value)}
              />
            </label>
            <span className="env">
              <i />
              {import.meta.env.VITE_ENVIRONMENT || 'Local'}
            </span>
            <select aria-label="Period" value={days} onChange={(e) => range(Number(e.target.value))}>
              <option value="1">Last 24 hours</option>
              <option value="7">Last 7 days</option>
              <option value="30">Last 30 days</option>
              <option value="0">All time</option>
            </select>
            <button
              aria-label="Toggle theme"
              onClick={() => {
                localStorage.theme = theme ? 'light' : 'dark'
                toggle(!theme)
              }}
            >
              {theme ? <Sun /> : <Moon />}
            </button>
            <button aria-label="Notifications" onClick={() => open(!alerts)} className="relative">
              <Bell />
              {summary.alerts.some((a: any) => !a.seen) && <i />}
            </button>
            <Link className="avatar" to="/settings">
              {user.name
                .split(' ')
                .map((s: string) => s[0])
                .slice(0, 2)
                .join('')}
            </Link>
          </div>
          {alerts && (
            <div className="popover">
              <Panel
                title="Notifications"
                action={
                  <button
                    className="link"
                    onClick={() => act(() => api.post('/notifications/read'), 'Marked as read')}
                  >
                    Mark all read
                  </button>
                }
              >
                <Table
                  rows={summary.alerts}
                  fields={{
                    Alert: (r) => <span className={r.seen ? '' : 'font-semibold'}>{r.message}</span>,
                    Time: (r) => date(r.createdAt),
                  }}
                />
              </Panel>
            </div>
          )}
          <div className="content stack">
            <div className="heading">
              <div>
                <h1>{title || 'Overview'}</h1>
                <p>
                  {page === 'overview'
                    ? 'Monitor pipeline health and data quality across ' + user.organization.name + '.'
                    : user.organization.name + ' / ' + title}
                </p>
              </div>
              <div className="row">
                <B
                  variant="outline"
                  aria-label="Refresh"
                  onClick={() => act(() => query.refetch(), 'Refreshed')}
                >
                  <RefreshCw size={16} />
                </B>
                {page === 'overview' && admin && (
                  <B onClick={() => navigate('/sources')}>
                    <Upload size={16} />
                    Upload CSV
                  </B>
                )}
              </div>
            </div>
            {query.error && (
              <div role="alert">Data refresh failed. Showing the last successful snapshot.</div>
            )}
            {screens[page] || <Quality key={page + jobId} page={page} />}
          </div>
        </main>
        {toast && (
          <div className="toast" role="status">
            {toast}
          </div>
        )}
      </div>
    </Console.Provider>
  )
}
createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
)
