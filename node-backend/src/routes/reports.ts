import { Router } from 'express'
import { z } from 'zod'
import { db } from '../utils/config'
import { data, Fault } from '../services/data'
import { engineer } from '../middleware/auth'
import { existsSync, readFileSync } from 'fs'
import PDFDocument from 'pdfkit'
export const reports = Router()
export function measurements() {
  return Object.fromEntries(
    [
      'quality',
      'performance',
      'ai',
      'reliability',
      'coverage',
      'anomalies',
      'http',
      'http-baseline',
    ].map((name) => {
      const path = '../evaluation/reports/' + name + '.json'
      return [name, existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')) : null]
    }),
  )
}
reports.get('/', async (req, res) => {
  res.json(
    await db.report.findMany({
      where: { org: res.locals.user.org },
      select: { id: true, kind: true, runId: true, createdAt: true },
      orderBy: { createdAt: 'desc' },
    }),
  )
})
reports.post('/', engineer, async (req, res) => {
  const { kind, runId } = z
    .object({
      kind: z.enum([
        'quality',
        'pipeline',
        'investigation',
        'rejected',
        'profile',
        'schema',
        'performance',
        'ai',
      ]),
      runId: z.string().uuid().optional(),
    })
    .parse(req.body)
  const { org } = res.locals.user
  let body
  if (['performance', 'ai'].includes(kind)) body = measurements()[kind]
  else {
    if (!runId) throw new Fault(422, 'Select a job')
    const job = await data('GET', '/jobs/' + runId, org)
    if (job.status !== 'SUCCEEDED') throw new Fault(409, 'Wait for completion')
    if (kind === 'rejected') {
      body = []
      for (let i = 0; i < job.result.failed; i += 5000)
        body.push(...(await data('GET', '/jobs/' + runId + '/rejected?limit=5000&offset=' + i, org)))
    } else
      body =
        kind === 'schema'
          ? job.result.changes
          : kind === 'profile'
            ? job.result.profile
            : kind === 'pipeline'
              ? job.pipeline_steps
              : kind === 'investigation'
                ? job.investigation_reports[0]
                : job.result
    if (body) body = { name: job.name, runId, generatedAt: new Date().toISOString(), data: body }
  }
  if (!body) throw new Fault(422, 'No results available')
  const report = await db.report.create({ data: { org, runId, kind, payload: body } })
  res.status(201).json({ id: report.id })
})
const quote = (v: any) => {
  const text = typeof v === 'string' ? v : (JSON.stringify(v) ?? '')
  return '"' + (/^[=+@\-\t\r]/.test(text) ? "'" : '') + text.replaceAll('"', '""') + '"'
}
reports.get('/:id/:format', async (req, res) => {
  const report = await db.report.findFirstOrThrow({
    where: { id: req.params.id, org: res.locals.user.org },
  })
  if (report.kind === 'rejected' && res.locals.user.role === 'VIEWER') throw new Fault(403, 'Restricted')
  const format = z.enum(['csv', 'pdf', 'json']).parse(req.params.format)
  res.attachment('sentinel-' + report.kind + '-' + report.id + '.' + format)
  if (format === 'pdf') {
    const doc = new PDFDocument({ margin: 42 })
    doc.pipe(res)
    doc
      .fontSize(18)
      .text('DataSentinel / ' + report.kind)
      .moveDown()
      .fontSize(10)
      .text(report.createdAt.toISOString())
      .moveDown()
      .text(JSON.stringify(report.payload, null, 2))
    doc.end()
  } else if (format === 'csv') {
    const value = report.payload as any
    const list = Array.isArray(value.data) ? value.data : [value.data || value]
    const keys = Object.keys(list[0] || {})
    res
      .type('csv')
      .send(
        [
          ['generated_at', 'run_id', ...keys],
          ...list.map((row: any) => [
            report.createdAt.toISOString(),
            report.runId,
            ...keys.map((k) => row[k]),
          ]),
        ]
          .map((row) => row.map(quote).join(','))
          .join('\r\n'),
      )
  } else res.json(report)
})
