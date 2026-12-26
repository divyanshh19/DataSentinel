import {
  Area,
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ShieldCheck,
  Workflow,
  CircleCheckBig,
  Database,
  FileWarning,
  TriangleAlert,
  ArrowUpRight,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { useApp, Panel, fmt, Tag, Table, date, Empty } from '../components/shared'
export function Chart({ data, keys, bars = false }: { data: any[]; keys: string[]; bars?: boolean }) {
  const colors = ['#316ff5', '#10b6a1', '#f49532']
  if (!data.length) return <Empty text="Run a pipeline to see this trend" />
  return (
    <>
      <div className="legend">
        {keys.map((k, i) => (
          <span key={k}>
            <i style={{ background: colors[i] }} />
            {k}
          </span>
        ))}
      </div>
      <div className="chart">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ top: 8, left: -12, right: 18, bottom: 0 }}>
            <defs>
              <linearGradient id="blue" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#3175ff" stopOpacity=".22" />
                <stop offset="1" stopColor="#3175ff" stopOpacity=".01" />
              </linearGradient>
            </defs>
            <CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="4 4" />
            <XAxis
              dataKey="label"
              tickLine={false}
              axisLine={false}
              minTickGap={25}
              tick={{ fontSize: 11, fill: 'var(--muted)' }}
            />
            <YAxis
              tickLine={false}
              axisLine={false}
              tick={{ fontSize: 11, fill: 'var(--muted)' }}
              domain={keys[0] === 'Quality %' ? ['dataMin - 1', 100] : [0, 'auto']}
            />
            <Tooltip
              contentStyle={{ background: 'var(--panel)', borderColor: 'var(--line)', borderRadius: 8 }}
            />
            {keys.map((k, i) =>
              bars ? (
                <Bar
                  isAnimationActive={false}
                  key={k}
                  dataKey={k}
                  fill={colors[i]}
                  maxBarSize={30}
                  radius={[4, 4, 0, 0]}
                />
              ) : i ? (
                <Line
                  isAnimationActive={false}
                  key={k}
                  dataKey={k}
                  stroke={colors[i]}
                  strokeDasharray="5 5"
                />
              ) : (
                <Area
                  isAnimationActive={false}
                  key={k}
                  dataKey={k}
                  type="monotone"
                  strokeWidth={2.5}
                  stroke={colors[i]}
                  fill="url(#blue)"
                  dot={{ r: 3, fill: colors[i] }}
                />
              ),
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </>
  )
}
export function Runs({ short = false }) {
  const { runs, select, runJob, write } = useApp()
  return (
    <Table
      rows={short ? runs.slice(0, 5) : runs}
      fields={{
        Pipeline: (r) => (
          <button className="link" onClick={() => select(r.id, 'pipelines')}>
            {r.name}
          </button>
        ),
        Status: (r) => <Tag value={r.status} />,
        Rows: (r) => fmt(r.processed),
        Duration: (r) => fmt(r.result?.duration, 's'),
        Started: (r) => date(r.started_at),
        ...(!short
          ? {
              Action: (r: any) =>
                r.status === 'FAILED' && write ? (
                  <button className="link" onClick={() => runJob(r.pipeline_id, r.id)}>
                    Retry
                  </button>
                ) : (
                  r.kind
                ),
            }
          : {}),
      }}
    />
  )
}
export function Issues({ short = false }) {
  const { issues, pick } = useApp()
  return (
    <Table
      rows={short ? issues.slice(0, 5) : issues}
      fields={{
        Incident: (r) => (
          <button className="link" onClick={() => pick(r.id, 'incidents')}>
            {r.title}
          </button>
        ),
        Severity: (r) => <Tag value={r.severity} />,
        Status: (r) => <Tag value={r.status} />,
      }}
    />
  )
}
export function Overview() {
  const { runs, issues, summary } = useApp()
  const success = runs.filter((r: any) => r.status === 'SUCCEEDED' && r.kind === 'ETL')
  const done = runs.filter((r: any) => ['SUCCEEDED', 'FAILED'].includes(r.status) && r.kind === 'ETL')
  const sum = (field: string) => success.reduce((n: number, r: any) => n + r.result[field], 0)
  const total = sum('total'),
    bad = sum('failed')
  const active = issues.filter((i: any) => i.activeKey)
  const cards = [
    ['Quality score', fmt(total ? (100 * (total - bad)) / total : null, '%'), ShieldCheck, 'quality'],
    ['Active pipelines', new Set(runs.map((r: any) => r.pipeline_id)).size, Workflow, 'pipelines'],
    [
      'Success rate',
      fmt(done.length ? (100 * success.length) / done.length : null, '%'),
      CircleCheckBig,
      'pipelines',
    ],
    ['Rows processed', fmt(total), Database, 'datasets'],
    ['Rejected rows', fmt(bad), FileWarning, 'quality'],
    ['Open incidents', active.length, TriangleAlert, 'incidents'],
  ] as const
  const chart = [...success]
    .reverse()
    .map(({ result: r, started_at }: any) => ({
      label: new Date(started_at + 'Z').toLocaleTimeString('en-GB'),
      'Quality %': r.score,
      Processed: r.total,
      Rejected: r.failed,
      Seconds: r.duration,
      Expected: r.expected,
    }))
  const scores = success[0]?.result.dimensions || {}
  return (
    <>
      <div className="kpis">
        {cards.map(([name, value, Icon, path], i) => (
          <Link className={'kpi color' + i} key={name} to={'/' + path}>
            <div>
              <span>
                <Icon size={18} />
              </span>
              {name}
            </div>
            <strong>{value}</strong>
          </Link>
        ))}
      </div>
      <div className="two">
        <Panel title="Data quality trend">
          <Chart data={chart} keys={['Quality %']} />
        </Panel>
        <Panel title="Record volume">
          <Chart data={chart} keys={['Processed', 'Rejected']} bars />
        </Panel>
      </div>
      <div className="two wide">
        <Panel
          title="Recent pipeline runs"
          action={
            <Link to="/pipelines">
              View all <ArrowUpRight size={14} />
            </Link>
          }
        >
          <Runs short />
        </Panel>
        <Panel
          title="Recent incidents"
          action={
            <Link to="/incidents">
              View all <ArrowUpRight size={14} />
            </Link>
          }
        >
          <Issues short />
        </Panel>
      </div>
      <div className="two">
        <Panel title="Quality dimensions · latest run">
          <div className="pad">
            {Object.entries(scores).map(([name, v]) => (
              <div key={name} className="meter">
                {name}
                <b>{fmt(v, '%')}</b>
                <progress value={Number(v)} max="100" />
              </div>
            ))}
            {!success.length && <Empty />}
          </div>
        </Panel>
        <Panel title="Pipeline duration">
          <Chart data={chart} keys={['Seconds']} />
        </Panel>
        <Panel title="Expected vs actual volume">
          <Chart data={chart} keys={['Processed', 'Expected']} />
        </Panel>
        <Panel title="Incident severity">
          <Chart
            data={['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((label) => ({
              label,
              Incidents: issues.filter((i: any) => i.severity === label).length,
            }))}
            keys={['Incidents']}
            bars
          />
        </Panel>
        <Panel title="Failed validation rules">
          <Table
            rows={success.flatMap((r: any) =>
              Object.entries(r.result.failures).map(([rule, n]) => ({ rule, n, name: r.name })),
            )}
            fields={{ Rule: 'rule', Failures: 'n', Pipeline: 'name' }}
          />
        </Panel>
        <Panel title="Recent alerts">
          <Table rows={summary.alerts} fields={{ Message: 'message', Time: (r) => date(r.createdAt) }} />
        </Panel>
      </div>
    </>
  )
}
