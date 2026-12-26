import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api, download } from '../services/api'
import { useApp, B, Panel, Table, Tag, date, Json, values, Empty, fmt } from '../components/shared'
import { Chart, Issues } from './Overview'
const transitions: Record<string, string[]> = {
  OPEN: ['ACKNOWLEDGED', 'INVESTIGATING', 'RESOLVED'],
  ACKNOWLEDGED: ['INVESTIGATING', 'RESOLVED'],
  INVESTIGATING: ['RESOLVED'],
  RESOLVED: ['CLOSED', 'OPEN'],
  CLOSED: ['OPEN'],
}
export function Incidents({ ai = false }) {
  const { summary, issues, issue, pick, act, write, members, select, generate } = useApp()
  const attempts = summary.runs.filter(
    (r: any) => r.kind === 'INVESTIGATE' && r.result?.incident_id === issue?.id,
  )
  const patch = (body: any) => act(() => api.patch('/incidents/' + issue.id, body), 'Incident updated')
  const metrics = summary.operations
  return (
    <>
      {!ai && (
        <>
          <Panel title="Response metrics">
            <div className="stats">
              {Object.entries(metrics).map(([k, v]) => (
                <div key={k}>
                  {k.toUpperCase()}
                  <strong>{fmt(v, k.startsWith('m') ? 's' : '%')}</strong>
                </div>
              ))}
            </div>
          </Panel>
          <Panel title="Incident queue">
            <Issues />
          </Panel>
        </>
      )}
      <Panel
        title={ai ? 'Investigation workspace' : 'Incident details'}
        action={
          <select
            aria-label="Choose incident"
            value={issue?.id || ''}
            onChange={(e) => pick(e.target.value)}
          >
            {issues.map((i: any) => (
              <option key={i.id} value={i.id}>
                {i.title}
              </option>
            ))}
          </select>
        }
      >
        {issue ? (
          <div className="pad stack">
            <div className="row">
              <Tag value={issue.severity} />
              <Tag value={issue.status} />
              <b>{issue.title}</b>
              <button className="link" onClick={() => select(issue.runId, 'quality')}>
                View affected run
              </button>
            </div>
            {ai ? (
              <>
                {write && (
                  <form
                    className="row"
                    onSubmit={(e) => {
                      e.preventDefault()
                      const f = e.currentTarget
                      act(
                        () => api.post('/incidents/' + issue.id + '/investigate', values(f)),
                        'Investigation queued',
                        () => f.reset(),
                      )
                    }}
                  >
                    <input
                      name="question"
                      maxLength={500}
                      placeholder="Optional follow-up question about this incident"
                    />
                    <B>Investigate</B>
                  </form>
                )}
                {summary.runs
                  .filter((r: any) => r.kind === 'INVESTIGATE' && !r.result)
                  .slice(0, 3)
                  .map((r: any) => (
                    <div key={r.id}>
                      {r.name} · <Tag value={r.status} /> {r.error}
                    </div>
                  ))}
                {attempts.map((r: any) => (
                  <Investigation key={r.id} id={r.id} generate={generate} />
                ))}
                {!attempts.length && <Empty text="No investigation reports yet" />}
              </>
            ) : (
              <>
                {write && (
                  <>
                    <div className="row">
                      <select
                        aria-label="Assign incident"
                        value={issue.assigneeId || ''}
                        onChange={(e) => patch({ assigneeId: e.target.value || null })}
                      >
                        <option value="">Unassigned</option>
                        {members
                          .filter((m: any) => m.active)
                          .map((m: any) => (
                            <option key={m.id} value={m.id}>
                              {m.name}
                            </option>
                          ))}
                      </select>
                      <B variant="outline" onClick={() => patch({ escalate: true })}>
                        Escalate
                      </B>
                      <Link to="/investigation">Investigate with AI →</Link>
                    </div>
                    <form
                      className="row"
                      key={issue.id + issue.status}
                      onSubmit={(e) => {
                        e.preventDefault()
                        const body: any = values(e.currentTarget)
                        if (!body.status) delete body.status
                        if (body.status === 'RESOLVED' && !confirm('Resolve this incident?')) return
                        patch(body)
                        e.currentTarget.reset()
                      }}
                    >
                      <select name="status" aria-label="Change status">
                        <option value="">Comment only</option>
                        {transitions[issue.status].map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                      <input name="note" placeholder="Comment or resolution notes" />
                      <B>Update incident</B>
                    </form>
                  </>
                )}
                <Table
                  rows={issue.history}
                  fields={{
                    Time: (r) => date(r.createdAt),
                    Actor: 'actor',
                    Change: 'action',
                    Note: 'note',
                  }}
                />
              </>
            )}
          </div>
        ) : (
          <Empty text="No incidents for this period" />
        )}
      </Panel>
    </>
  )
}
function Investigation({ id, generate }: any) {
  const { act, write } = useApp()
  const { data: job } = useQuery({
    queryKey: ['job', id],
    queryFn: async () => (await api.get('/jobs/' + id)).data,
  })
  if (!job) return <div className="skeleton" />
  const r = job.result,
    report = job.investigation_reports[0]
  return (
    <article className="stack">
      <div className="row">
        <b>{r.provider}</b>
        {date(job.ended_at)}
        <Tag value={report.review} />
      </div>
      {r.question && <blockquote>{r.question}</blockquote>}
      <Table
        limit={15}
        rows={job.tool_audit}
        fields={{ 'MCP diagnostic': 'tool', Status: 'status', Seconds: (v) => fmt(v.duration) }}
      />
      <details>
        <summary>Observed evidence and sanitized logs</summary>
        <Json value={r.evidence} />
      </details>
      {['documents', 'hypotheses', 'missing', 'recommendations'].map((k) => (
        <div key={k}>
          <h3 className="capitalize">{k}</h3>
          {r[k]?.map((v: any, i: number) => (
            <p key={i}>{typeof v === 'string' ? v : v.title + ' · ' + v.citation}</p>
          ))}
        </div>
      ))}
      <div className="row">
        {write &&
          report.review === 'PENDING' &&
          ['APPROVED', 'REJECTED'].map((decision) => (
            <B
              key={decision}
              variant="outline"
              onClick={() =>
                act(() => api.post('/jobs/' + id + '/review', { decision }), 'Review saved')
              }
            >
              {decision === 'APPROVED' ? 'Approve' : 'Reject'}
            </B>
          ))}
        {write && <B onClick={() => generate('investigation', id)}>Create report</B>}
      </div>
    </article>
  )
}
export function Reports() {
  const { act, summary, generate, write } = useApp()
  const { data = [] } = useQuery({
    queryKey: ['reports'],
    queryFn: async () => (await api.get('/reports')).data,
  })
  return (
    <>
      {write && (
        <Panel title="Generate report">
          <form
            className="fields"
            onSubmit={(e) => {
              e.preventDefault()
              const v = values(e.currentTarget)
              generate(v.kind, v.runId)
            }}
          >
            <label>
              Report type
              <select name="kind">
                {[
                  'quality',
                  'pipeline',
                  'rejected',
                  'profile',
                  'schema',
                  'investigation',
                  'performance',
                  'ai',
                ].map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <label>
              Completed run
              <select name="runId">
                {summary.runs
                  .filter((r: any) => r.status === 'SUCCEEDED')
                  .map((r: any) => (
                    <option key={r.id} value={r.id}>
                      {r.name} · {r.id.slice(0, 6)}
                    </option>
                  ))}
              </select>
            </label>
            <B>Generate report</B>
          </form>
        </Panel>
      )}
      <Panel title="Saved reports">
        <Table
          rows={data}
          fields={{
            Type: 'kind',
            Generated: (r) => date(r.createdAt),
            Run: 'runId',
            Download: (r) =>
              r.kind === 'rejected' && !write ? (
                'Restricted'
              ) : (
                <div className="row">
                  {['csv', 'json', 'pdf'].map((f) => (
                    <button
                      className="link"
                      key={f}
                      onClick={() =>
                        act(() => download('/reports/' + r.id + '/' + f, r.kind + '.' + f), 'Downloaded')
                      }
                    >
                      {f.toUpperCase()}
                    </button>
                  ))}
                </div>
              ),
          }}
        />
      </Panel>
    </>
  )
}
export function Settings() {
  const { admin, user, members, act, summary } = useApp()
  return (
    <>
      <Panel title={user.organization.name}>
        <div className="pad stack">
          <div>
            {user.name} · {user.email} · {user.role}
          </div>
          <label className="row">
            <input
              type="checkbox"
              checked={!!summary.preferences?.email}
              onChange={(e) =>
                act(() => api.put('/preferences', { email: e.target.checked }), 'Preference saved')
              }
            />
            Email alerts
          </label>
          {admin && (
            <form
              className="row"
              onSubmit={(e) => {
                e.preventDefault()
                const v = values(e.currentTarget)
                act(
                  () => api.patch('/organization', v),
                  'Organization updated',
                  () => location.reload(),
                )
              }}
            >
              <input name="name" defaultValue={user.organization.name} required />
              <B variant="outline">Rename</B>
            </form>
          )}
        </div>
      </Panel>
      {admin && (
        <Panel title="Workspace members">
          <form
            className="fields"
            onSubmit={(e) => {
              e.preventDefault()
              const f = e.currentTarget
              act(
                () => api.post('/users', values(f)),
                'Member created',
                () => f.reset(),
              )
            }}
          >
            <input name="name" placeholder="Full name" required />
            <input name="email" type="email" placeholder="Email" required />
            <input
              type="password"
              name="password"
              minLength={10}
              placeholder="Initial password"
              required
            />
            <select name="role">
              <option>VIEWER</option>
              <option>ENGINEER</option>
              <option>ADMIN</option>
            </select>
            <B>Add user</B>
          </form>
          <Table
            rows={members}
            fields={{
              Name: 'name',
              Email: 'email',
              Role: (r) => (
                <select
                  disabled={r.id === user.id}
                  value={r.role}
                  onChange={(e) =>
                    act(
                      () => api.patch('/users/' + r.id, { active: r.active, role: e.target.value }),
                      'Role saved',
                    )
                  }
                >
                  <option>VIEWER</option>
                  <option>ENGINEER</option>
                  <option>ADMIN</option>
                </select>
              ),
              Access: (r) =>
                r.id !== user.id && (
                  <button
                    className="link"
                    onClick={() =>
                      act(
                        () => api.patch('/users/' + r.id, { role: r.role, active: !r.active }),
                        'Access updated',
                      )
                    }
                  >
                    {r.active ? 'Disable' : 'Enable'}
                  </button>
                ),
            }}
          />
        </Panel>
      )}
    </>
  )
}
export function Benchmarks() {
  const { data, error } = useQuery({
    queryKey: ['benchmarks'],
    queryFn: async () => (await api.get('/benchmarks')).data,
  })
  if (error) return <div role="alert">Measurements unavailable</div>
  if (!data) return <div className="skeleton" />
  const quality = Object.entries(data.quality || {}).map(([label, q]: any) => ({ label, ...q.record }))
  const throughput = Object.entries(data.performance?.results || {}).map(([size, x]: any) => ({
    label: fmt(size),
    'Rows / sec': Math.round(x.median.rows_per_second),
    ...x.median,
  }))
  const methods = Object.entries(data.anomalies || {}).map(([label, m]: any) => ({ label, ...m }))
  const rate = (n: any) => (n == null ? '—' : fmt(n * 100, '%'))
  const scores = {
    Precision: (r: any) => rate(r.precision),
    Recall: (r: any) => rate(r.recall),
    F1: (r: any) => fmt(r.f1),
    Accuracy: (r: any) => rate(r.accuracy),
  }
  const cases = data.reliability?.cases || []
  const attempted = cases.filter((r: any) => r.status !== 'NOT RUN')
  const metrics = data.ai?.metrics
  return (
    <>
      <Panel title="Record detection · independent labels">
        <Table
          rows={quality}
          fields={{ Fixture: 'label', ...scores, TP: 'tp', FP: 'fp', FN: 'fn', TN: 'tn' }}
        />
      </Panel>
      <div className="two">
        <Panel title="Median throughput · CSV to SQLite">
          {throughput.length ? (
            <Chart data={throughput} keys={['Rows / sec']} bars />
          ) : (
            <Empty text="NOT RUN" />
          )}
        </Panel>
        <Panel title="Benchmark trials">
          <Table
            rows={throughput}
            fields={{
              Orders: 'label',
              Time: (r) => r.pipeline_seconds.toFixed(4) + ' s',
              'Peak RSS': (r) => fmt(r.peak_rss_mb, ' MB'),
              CPU: (r) => fmt(r.cpu_process_pct, '%'),
            }}
          />
          <p className="pad">{data.performance?.scope}</p>
        </Panel>
        <Panel title="Anomaly detection · held-out volume">
          <Table rows={methods} fields={{ Method: 'label', ...scores }} />
        </Panel>
        <Panel title="Retrieval and generation">
          {metrics ? (
            <>
              <div className="stats">
                {Object.entries(metrics).map(([k, v]) => (
                  <div key={k}>
                    {k}
                    <strong>{Number(v).toFixed(3)}</strong>
                  </div>
                ))}
              </div>
              <div className="pad">
                {data.ai.method} · {data.ai.cases} cases<p>{data.ai.review}</p>
                <p>
                  Gemini evaluation · {data.ai.trials?.[0]?.LLM ? 'See raw measurements' : 'NOT RUN'}
                </p>
              </div>
            </>
          ) : (
            <Empty text="NOT RUN" />
          )}
        </Panel>
        <Panel
          title="Recovery simulations"
          action={
            attempted.length ? (
              <b>
                {data.reliability.passed} of {attempted.length} passed
              </b>
            ) : null
          }
        >
          <Table
            rows={cases}
            fields={{
              Case: 'case',
              Status: 'status',
              Detection: (r) => fmt(r.detection_seconds, 's'),
              Recovery: (r) => fmt(r.recovery_seconds, 's'),
            }}
          />
        </Panel>
        <Panel title="Statement coverage">
          {data.coverage ? (
            <div className="pad">
              {Object.entries({
                'Python app': data.coverage.python_app_statements_pct,
                'Node gateway · Jest imports': data.coverage.jest_imported_gateway.statements.pct,
              }).map(([name, v]) => (
                <div key={name} className="meter">
                  {name}
                  <b>{fmt(v, '%')}</b>
                  <progress value={Number(v)} max={100} />
                </div>
              ))}
              <p>{date(data.coverage.collected)}</p>
            </div>
          ) : (
            <Empty text="NOT RUN" />
          )}
        </Panel>
      </div>
      <Panel title="Measurement details">
        <div className="pad stack">
          {Object.entries(data).map(([k, v]) => (
            <details key={k}>
              <summary className="capitalize">{k}</summary>
              {v ? <Json value={v} /> : <Empty text="NOT RUN" />}
            </details>
          ))}
        </div>
      </Panel>
    </>
  )
}
