import express, { ErrorRequestHandler } from 'express'
import helmet from 'helmet'
import cors from 'cors'
import cookies from 'cookie-parser'
import { rateLimit } from 'express-rate-limit'
import { randomUUID } from 'crypto'
import multer from 'multer'
import { Gauge, Histogram, register } from 'prom-client'
import FormData from 'form-data'
import { z } from 'zod'
import { db, env, log, origin } from './utils/config'
import { auth, authenticate, admin, engineer, users } from './middleware/auth'
import { data, Fault } from './services/data'
import { operations, change, update } from './services/incidents'
import { reports, measurements } from './routes/reports'

const latency = new Histogram({
  name: 'sentinel_api_seconds',
  help: 'Request latency',
  labelNames: ['method', 'status'],
})
new Gauge({
  name: 'sentinel_active_incidents',
  help: 'Unresolved incidents',
  async collect() {
    this.set(await db.incident.count({ where: { activeKey: { not: null } } }))
  },
})
export const app = express()
app.use(helmet(), cors({ origin, credentials: true }), cookies(), express.json({ limit: '64kb' }))
app.use((req, res, next) => {
  const cid = randomUUID()
  res.locals.cid = cid
  if (
    req.path.startsWith('/api/auth/') &&
    req.headers.origin &&
    req.headers.origin !== origin &&
    !(
      env.NODE_ENV !== 'production' &&
      ['http://127.0.0.1:5173', 'http://localhost:5173'].includes(req.headers.origin)
    )
  )
    return next(new Fault(403, 'Untrusted origin'))
  res.setHeader('X-Correlation-Id', cid)
  const end = latency.startTimer()
  res.on('finish', () => {
    end({ method: req.method, status: res.statusCode })
    log.info({ cid, method: req.method, path: req.path, status: res.statusCode })
  })
  next()
})
app.get('/health', async (req, res) => {
  await db.$queryRaw`SELECT 1`
  res.json({ status: 'ok' })
})
app.get('/metrics', async (req, res) => {
  res.type(register.contentType).send(await register.metrics())
})
const api = express.Router()
app.use('/api', rateLimit({ limit: 600, windowMs: 60000 }), api)
api.use('/auth', auth)
api.use(authenticate)
api.use('/users', users)
api.use('/reports', reports)
api.get('/benchmarks', (req, res) => res.json(measurements()))
api.patch('/organization', admin, async (req, res) => {
  await db.organization.update({
    where: { id: res.locals.user.org },
    data: { name: z.string().trim().min(2).max(100).parse(req.body.name) },
  })
  res.sendStatus(204)
})
// Share only overlapping reads by the same authenticated principal. Never retain a settled result.
const inFlight = new Map<string, Promise<unknown>>()
api.get('/overview', async (req, res) => {
  const { org, id, role } = res.locals.user
  const scope = JSON.stringify([org, id, role])
  let pending = inFlight.get(scope)
  if (!pending) {
    pending = readOverview(org, id, role, res.locals.cid).finally(() => inFlight.delete(scope))
    inFlight.set(scope, pending)
  }
  res.json(await pending)
})
async function readOverview(org: string, id: string, role: string, cid: string) {
  const [summary, incidents, alerts, preferences, logs] = await Promise.all([
    data('GET', '/overview', org, undefined, cid),
    db.incident.findMany({
      where: { org },
      include: { history: { orderBy: { createdAt: 'asc' } } },
      orderBy: { updatedAt: 'desc' },
    }),
    db.notification.findMany({ where: { userId: id }, orderBy: { createdAt: 'desc' }, take: 80 }),
    db.preference.findUnique({ where: { userId: id } }),
    db.audit.findMany({ where: { org }, orderBy: { createdAt: 'desc' }, take: 100 }),
  ])
  if (role === 'VIEWER') for (const d of summary.datasets) d.preview = []
  return {
    ...summary,
    incidents,
    alerts,
    logs,
    preferences,
    operations: operations(incidents, summary.runs),
  }
}
api.post('/notifications/read', async (req, res) => {
  await db.notification.updateMany({ where: { userId: res.locals.user.id }, data: { seen: true } })
  res.sendStatus(204)
})
api.put('/preferences', async (req, res) => {
  const userId = res.locals.user.id,
    email = z.boolean().parse(req.body.email)
  await db.preference.upsert({ where: { userId }, create: { userId, email }, update: { email } })
  res.sendStatus(204)
})
api.post(
  '/datasets',
  admin,
  multer({
    limits: { fileSize: Number(env.MAX_UPLOAD_MB || 128) * 1048576, files: 1, fields: 3 },
  }).single('file'),
  async (req, res) => {
    if (!req.file || !req.file.originalname.toLowerCase().endsWith('.csv'))
      throw new Fault(415, 'Select a CSV file')
    const form = new FormData()
    form.append('file', req.file.buffer, { filename: 'source.csv', contentType: 'text/csv' })
    form.append('name', req.body.name || req.file.originalname)
    form.append('entity', req.body.entity || 'records')
    res.status(201).json(await data('POST', '/datasets', res.locals.user.org, form, res.locals.cid))
  },
)
const uuid = z.string().uuid()
const key = (value: unknown) => z.string().min(1).max(150).optional().parse(value) || randomUUID()
api.post(['/sources', '/pipelines'], admin, async (req, res) => {
  res
    .status(201)
    .json(
      await data(
        'POST',
        req.path + (req.query.test === 'true' ? '?test=true' : ''),
        res.locals.user.org,
        req.body,
        res.locals.cid,
      ),
    )
})
api.post('/rules', engineer, async (req, res) => {
  res.status(201).json(await data('POST', '/rules', res.locals.user.org, req.body, res.locals.cid))
})
api.put('/rules/:id', engineer, async (req, res) => {
  res.json(
    await data(
      'PUT',
      '/rules/' + uuid.parse(req.params.id),
      res.locals.user.org,
      req.body,
      res.locals.cid,
    ),
  )
})
api.post('/jobs', engineer, async (req, res) => {
  const body = z
    .object({
      kind: z.enum(['ETL', 'CHECK']).default('ETL'),
      pipeline_id: uuid,
      rule_id: uuid.optional(),
    })
    .parse(req.body)
  res
    .status(202)
    .json(
      await data(
        'POST',
        '/jobs',
        res.locals.user.org,
        body,
        res.locals.cid,
        key(req.headers['idempotency-key']),
      ),
    )
})
api.get('/jobs/:id', async (req, res) => {
  res.json(
    await data(
      'GET',
      '/jobs/' + uuid.parse(req.params.id),
      res.locals.user.org,
      undefined,
      res.locals.cid,
    ),
  )
})
api.get('/jobs/:id/rejected', engineer, async (req, res) => {
  const offset = z.coerce.number().int().min(0).default(0).parse(req.query.offset)
  res.json(
    await data(
      'GET',
      '/jobs/' + uuid.parse(req.params.id) + '/rejected?offset=' + offset,
      res.locals.user.org,
    ),
  )
})
api.post('/jobs/:id/retry', engineer, async (req, res) => {
  res
    .status(202)
    .json(await data('POST', '/jobs/' + uuid.parse(req.params.id) + '/retry', res.locals.user.org))
})
api.post('/jobs/:id/review', engineer, async (req, res) => {
  const decision = z.enum(['APPROVED', 'REJECTED']).parse(req.body.decision)
  res.json(
    await data(
      'POST',
      '/jobs/' + uuid.parse(req.params.id) + '/review?decision=' + decision,
      res.locals.user.org,
    ),
  )
})
api.patch('/incidents/:id', engineer, async (req, res) => {
  const { name, org } = res.locals.user
  res.json(await change(org, name, uuid.parse(req.params.id), update.parse(req.body)))
})
api.post('/incidents/:id/investigate', engineer, async (req, res) => {
  const org = res.locals.user.org
  const issue = await db.incident.findFirstOrThrow({ where: { org, id: uuid.parse(req.params.id) } })
  const history = await db.incident.findMany({
    where: { org, resolvedAt: { not: null }, kind: issue.kind },
    select: { id: true, kind: true, severity: true, resolution: true },
    take: 8,
  })
  const incident = {
    kind: issue.kind,
    id: issue.id,
    severity: issue.severity,
    run_id: issue.runId,
    occurrences: issue.occurrences,
  }
  const question = z.string().max(500).default('').parse(req.body.question)
  res
    .status(202)
    .json(
      await data(
        'POST',
        '/jobs',
        org,
        { kind: 'INVESTIGATE', incident, history, question },
        res.locals.cid,
        key(req.headers['idempotency-key']),
      ),
    )
})
const error: ErrorRequestHandler = (err, req, res, _next) => {
  void _next
  const status =
    err instanceof Fault
      ? err.status
      : err instanceof z.ZodError
        ? 422
        : err instanceof multer.MulterError
          ? 413
          : err.code === 'P2002'
            ? 409
            : err.code === 'P2025'
              ? 404
              : err.status || 500
  const message =
    err instanceof Fault
      ? err.message
      : status === 422
        ? 'Check all required fields'
        : status === 409
          ? 'Already exists'
          : status === 413
            ? 'Upload exceeds limit'
            : status === 404
              ? 'Not found'
              : 'Request failed'
  if (status >= 500) log.error({ cid: res.locals.cid, code: err.code, name: err.name })
  res.status(status).json({ error: message, correlation: res.locals.cid })
}
app.use(error)
