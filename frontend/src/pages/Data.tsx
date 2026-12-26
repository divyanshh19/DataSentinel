import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { UploadCloud, Play, Plus, ArrowRight, Check } from 'lucide-react'
import { api } from '../services/api'
import { B, Panel, Table, Tag, fmt, date, values, Json, Empty, useApp } from '../components/shared'
import { Runs } from './Overview'

function Entity() {
  return (
    <label>
      Destination
      <select name="entity">
        {['records', 'customers', 'products', 'orders', 'order_items', 'payments'].map((v) => (
          <option key={v}>{v}</option>
        ))}
      </select>
    </label>
  )
}
function Dataset({ id, set }: { id?: string; set?: (v: string) => void }) {
  const { summary } = useApp()
  return (
    <label>
      Dataset
      <select name="dataset_id" value={id} onChange={(e) => set?.(e.target.value)} required>
        {summary.datasets.map((d: any) => (
          <option value={d.id} key={d.id}>
            {d.name}
          </option>
        ))}
      </select>
    </label>
  )
}
export function Data({ source = false }) {
  const { summary, act, admin, filter } = useApp()
  const [mysql, switchMode] = useState(false),
    [preview, show] = useState<any>()
  const body = (f: HTMLFormElement) => (mysql ? values(f) : new FormData(f))
  return (
    <>
      {source && admin && (
        <Panel
          title="Connect a source"
          action={
            <button className="link" onClick={() => switchMode(!mysql)}>
              {mysql ? 'Upload CSV' : 'Configure MySQL'}
            </button>
          }
        >
          <form
            key={String(mysql)}
            className="fields"
            onSubmit={(e) => {
              e.preventDefault()
              const f = e.currentTarget
              act(
                () => api.post(mysql ? '/sources' : '/datasets', body(f)),
                'Dataset connected',
                () => f.reset(),
              )
            }}
          >
            <label>
              Dataset name
              <input name="name" placeholder="Order intake" required />
            </label>
            <Entity />
            {mysql ? (
              <>
                <label>
                  Connection alias
                  <input name="alias" placeholder="WAREHOUSE" required />
                </label>
                <label>
                  Table
                  <input name="table" required />
                </label>
                <label>
                  Incrementing key
                  <input name="cursor" required />
                </label>
                <B
                  type="button"
                  variant="outline"
                  onClick={(e) => {
                    const form = e.currentTarget.form!
                    act(() => api.post('/sources?test=true', body(form)), 'Connection verified')
                  }}
                >
                  Test connection
                </B>
              </>
            ) : (
              <label>
                CSV file
                <input type="file" accept=".csv" name="file" required />
              </label>
            )}
            <B>
              <UploadCloud size={16} />
              {mysql ? 'Connect' : 'Upload CSV'}
            </B>
          </form>
        </Panel>
      )}
      <Panel title="Dataset catalog">
        <Table
          rows={filter(summary.datasets)}
          fields={{
            Dataset: 'name',
            Source: (r) => summary.sources.find((s: any) => s.id === r.source_id)?.kind,
            Destination: 'entity',
            Columns: (r) => r.columns.length,
            Created: (r) => date(r.created_at),
            Preview: (r) => (
              <button className="link" onClick={() => show(r)}>
                Inspect
              </button>
            ),
          }}
        />
      </Panel>
      {preview && (
        <Panel title={preview.name}>
          <div className="pad">{preview.columns.join(' · ')}</div>
          <Table
            rows={preview.preview}
            fields={Object.fromEntries(preview.columns.map((k: string) => [k, k]))}
          />
        </Panel>
      )}
    </>
  )
}
export function Picker() {
  const { runs, jobId, select } = useApp()
  return (
    <select aria-label="Select run" value={jobId || ''} onChange={(e) => select(e.target.value)}>
      {runs.map((r: any) => (
        <option key={r.id} value={r.id}>
          {r.name} · {date(r.created_at)} · {r.id.slice(0, 5)}
        </option>
      ))}
    </select>
  )
}
export function Pipelines() {
  const { summary, job, admin, act, filter, write, runJob } = useApp()
  return (
    <>
      {admin && (
        <Panel title="Create pipeline">
          <form
            className="fields"
            onSubmit={(e) => {
              e.preventDefault()
              const f = e.currentTarget
              act(
                () => api.post('/pipelines', values(f)),
                'Pipeline created',
                () => f.reset(),
              )
            }}
          >
            <label>
              Pipeline name
              <input name="name" required placeholder="Daily orders" />
            </label>
            <Dataset />
            <label>
              Min. quality %
              <input
                type="number"
                name="threshold"
                min="0"
                max="100"
                step=".01"
                defaultValue="99"
                required
              />
            </label>
            <B>
              <Plus size={16} />
              Create pipeline
            </B>
          </form>
        </Panel>
      )}
      <Panel title="Pipeline registry">
        <Table
          rows={filter(summary.pipelines)}
          fields={{
            Name: 'name',
            'Source → target': (p) => {
              const d = summary.datasets.find((d: any) => d.id === p.dataset_id)
              return d?.name + ' → ' + d?.entity
            },
            Threshold: (p) => p.threshold + '%',
            Watermark: 'watermark',
            Execute: (p) =>
              write && (
                <B onClick={() => runJob(p.id)}>
                  <Play size={14} />
                  Run
                </B>
              ),
          }}
        />
      </Panel>
      <Panel title="Execution history">
        <Runs />
      </Panel>
      <Panel title="Execution details" action={<Picker />}>
        {job ? (
          <>
            <div className="row pad">
              <Tag value={job.status} />
              {fmt(job.processed)} rows <span>{job.id}</span>
            </div>
            <div className="stages">
              {['Extract', 'Validate', 'Reconcile', 'Complete'].map((s, i) => (
                <span key={s}>
                  {i > 0 && <ArrowRight size={15} />}
                  {job.pipeline_steps.some((p: any) => p.stage === s) && <Check size={16} />}
                  {s}
                </span>
              ))}
            </div>
            <Table
              rows={job.pipeline_steps}
              fields={{ Stage: 'stage', Message: 'detail', Time: (r) => date(r.created_at) }}
            />
          </>
        ) : (
          <Empty />
        )}
      </Panel>
    </>
  )
}
const hints: Record<string, string> = {
  NOT_NULL: 'No parameter',
  UNIQUE: 'No parameter',
  RANGE: 'min,max',
  REGEX: '[A-Z]+',
  TYPE: 'number, integer, text or date',
  ALLOWED: 'paid,refunded',
  FOREIGN_KEY: 'customers',
  COMPARE: 'other_column',
  TOTAL: 'price,quantity',
  DATE: 'No parameter',
  MIN_ROWS: '100',
  MAX_ROWS: '100000',
  FRESHNESS: 'Hours',
  SCHEMA: 'id,name,price',
  REFERENCE: 'products.product_id.price',
}
export function Rules() {
  const { summary, act, filter, write, select } = useApp()
  const [editing, edit] = useState<any>(),
    [dataset, choose] = useState(''),
    [type, set] = useState('NOT_NULL')
  const ds = summary.datasets.find((d: any) => d.id === dataset) || summary.datasets[0]
  const save = (r: any, id?: string) =>
    act(
      () => (id ? api.put('/rules/' + id, r) : api.post('/rules', r)),
      'Rule saved',
      () => edit(null),
    )
  return (
    <>
      {write && (
        <Panel title={editing ? 'Edit rule' : 'New validation rule'}>
          <form
            key={editing?.id || 'new'}
            className="fields"
            onSubmit={(e) => {
              e.preventDefault()
              save({ ...values(e.currentTarget), enabled: editing?.enabled ?? true }, editing?.id)
            }}
          >
            <Dataset id={ds?.id || ''} set={choose} />
            <label>
              Column
              <select name="field" defaultValue={editing?.field} required>
                {ds?.columns.map((c: string) => <option key={c}>{c}</option>)}
              </select>
            </label>
            <label>
              Check
              <select name="kind" value={type} onChange={(e) => set(e.target.value)}>
                {Object.keys(hints).map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <label>
              Parameter
              <input
                name="value"
                defaultValue={editing?.value}
                placeholder={hints[type]}
                required={hints[type] !== 'No parameter'}
              />
            </label>
            <label>
              Severity
              <select name="severity" defaultValue={editing?.severity || 'HIGH'}>
                {['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'].map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <B>Save rule</B>
            {editing && (
              <B variant="outline" type="button" onClick={() => edit(null)}>
                Cancel
              </B>
            )}
          </form>
        </Panel>
      )}
      <Panel title="Rule library">
        <Table
          rows={filter(summary.validation_rules)}
          fields={{
            Dataset: (r) => summary.datasets.find((d: any) => d.id === r.dataset_id)?.name,
            Column: 'field',
            Check: 'kind',
            Parameter: 'value',
            Severity: (r) => <Tag value={r.severity} />,
            Status: (r) => (r.enabled ? 'Enabled' : 'Disabled'),
            Actions: (r) => {
              const pipe = summary.pipelines.find((p: any) => p.dataset_id === r.dataset_id)
              return (
                write && (
                  <div className="row">
                    <button
                      className="link"
                      onClick={() => {
                        edit(r)
                        choose(r.dataset_id)
                        set(r.kind)
                      }}
                    >
                      Edit
                    </button>
                    <button className="link" onClick={() => save({ ...r, enabled: !r.enabled }, r.id)}>
                      {r.enabled ? 'Disable' : 'Enable'}
                    </button>
                    {pipe && r.enabled && (
                      <button
                        className="link"
                        onClick={() =>
                          act(
                            () =>
                              api.post('/jobs', { pipeline_id: pipe.id, rule_id: r.id, kind: 'CHECK' }),
                            'Check queued',
                            (v: any) => select(v.id, 'quality'),
                          )
                        }
                      >
                        Check
                      </button>
                    )}
                  </div>
                )
              )
            },
          }}
        />
      </Panel>
      <Panel title="Check history">
        <Runs />
      </Panel>
    </>
  )
}
export function Quality({ page }: { page: string }) {
  const { job, jobId, write, filter, generate } = useApp()
  const [offset, move] = useState(0)
  const r = job?.result
  const rejects = useQuery({
    queryKey: ['rejected', jobId, offset],
    queryFn: async () => (await api.get('/jobs/' + jobId + '/rejected?offset=' + offset)).data,
    enabled: !!r?.failed && page === 'quality' && write,
  })
  return (
    <>
      <Panel title="Pipeline run" action={<Picker />}>
        {r ? (
          <div className="stats">
            {Object.entries({
              'Quality score': fmt(r.score, '%'),
              Evaluated: fmt(r.total),
              Passed: fmt(r.passed),
              Rejected: fmt(r.failed),
              Duplicates: fmt(r.duplicates),
              'Missing values': fmt(r.missing),
              Freshness: fmt(r.freshness, 'h'),
            }).map(([n, v]) => (
              <div key={n}>
                {n}
                <strong>{v}</strong>
              </div>
            ))}
          </div>
        ) : (
          <Empty text={job?.status || 'No run selected'} />
        )}
      </Panel>
      {r && page === 'quality' && (
        <>
          <div className="two">
            <Panel title="Rule failures">
              <Table
                rows={Object.entries(r.failures).map(([rule, count]) => ({ rule, count }))}
                fields={{ Rule: 'rule', Failures: 'count' }}
              />
            </Panel>
            <Panel title="Dimension scores">
              <Table
                rows={Object.entries(r.dimensions).map(([label, score]) => ({ label, score }))}
                fields={{ Dimension: 'label', Score: (v) => fmt(v.score, '%') }}
              />
            </Panel>
          </div>
          {write && (
            <Panel
              title="Rejected records"
              action={
                <B variant="outline" onClick={() => generate('rejected', jobId)}>
                  Export report
                </B>
              }
            >
              {rejects.error ? (
                <div role="alert">Failed to load records</div>
              ) : (
                <Table
                  rows={filter(rejects.data || [])}
                  fields={{
                    Row: 'ordinal',
                    Source: 'source_row_id',
                    Failures: (v) => v.reasons.join(', '),
                    Original: (v) => (
                      <details>
                        <summary>Raw values</summary>
                        <Json value={v.raw} />
                      </details>
                    ),
                  }}
                />
              )}
              {r.failed > 100 && (
                <footer>
                  <button disabled={!offset} onClick={() => move(offset - 100)}>
                    Previous 100
                  </button>
                  <button disabled={offset + 100 >= r.failed} onClick={() => move(offset + 100)}>
                    Next 100
                  </button>
                </footer>
              )}
            </Panel>
          )}
        </>
      )}
      {r && page === 'profiling' && (
        <Panel title={'Column profile · ' + fmt(r.sample) + ' sampled rows'}>
          <Table
            rows={Object.entries(r.profile).map(([field, v]: any) => ({ field, ...v }))}
            fields={{
              Column: 'field',
              Type: 'type',
              Unique: 'unique',
              'Null %': 'null_pct',
              Min: 'min',
              Mean: (v) => fmt(v.mean),
              Median: 'median',
              Max: 'max',
              'Std. dev.': (v) => fmt(v.std),
              Outliers: 'outliers',
              Distribution: (v) => <Json value={v.top || v.distribution} />,
            }}
          />
        </Panel>
      )}
      {r && page === 'schema' && (
        <Panel title="Schema changes">
          <Table
            rows={r.changes}
            fields={{ Column: 'field', Change: 'change', Severity: (v) => <Tag value={v.severity} /> }}
          />
        </Panel>
      )}
      {r && page === 'anomalies' && (
        <Panel title="Anomalies · rolling baseline">
          <Table
            rows={r.anomalies}
            fields={{
              Metric: 'metric',
              Observed: (v) => fmt(v.observed),
              Expected: (v) => fmt(v.expected),
              Method: 'method',
              Score: (v) => fmt(v.score),
              Explanation: 'explanation',
            }}
          />
        </Panel>
      )}
    </>
  )
}
