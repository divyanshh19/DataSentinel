import { db, env, log } from '../utils/config'
import { data, Fault } from './data'
import { Prisma } from '@prisma/client'
import { Server } from 'socket.io'
import nodemailer from 'nodemailer'
import { randomUUID } from 'crypto'
import { z } from 'zod'
export const transitions: Record<string, string[]> = {
  OPEN: ['ACKNOWLEDGED', 'INVESTIGATING', 'RESOLVED'],
  ACKNOWLEDGED: ['INVESTIGATING', 'RESOLVED'],
  INVESTIGATING: ['RESOLVED'],
  RESOLVED: ['CLOSED', 'OPEN'],
  CLOSED: ['OPEN'],
}
type Tx = Prisma.TransactionClient
const event = z.object({
  id: z.string(),
  org: z.string(),
  run_id: z.string().nullable(),
  created_at: z.string(),
  payload: z.object({
    title: z.string(),
    kind: z.string(),
    severity: z.string(),
    pipeline_id: z.string().nullable(),
  }),
})
async function notify(tx: Tx, org: string, eventKey: string, message: string) {
  const members = await tx.user.findMany({
    where: { org, active: true },
    include: { preferences: true },
  })
  await tx.notification.createMany({
    data: members.map((u) => ({
      userId: u.id,
      eventKey,
      message,
      emailState: u.preferences?.email ? 'PENDING' : 'OFF',
    })),
  })
}
export async function consume(raw: unknown) {
  const e = event.parse(raw),
    { org, run_id: runId, payload: p } = e
  return db.$transaction(async (tx) => {
    if (await tx.processedEvent.findUnique({ where: { eventKey: e.id } })) return false
    await tx.processedEvent.create({ data: { org, eventKey: e.id } })
    if (p.kind !== 'COMPLETED') {
      const fingerprint = [org, p.pipeline_id || 'service', p.kind].join('/')
      const issue = await tx.incident.upsert({
        where: { activeKey: fingerprint },
        create: {
          org,
          runId,
          title: p.title,
          kind: p.kind,
          severity: p.severity,
          fingerprint,
          activeKey: fingerprint,
          occurredAt: new Date(e.created_at + 'Z'),
        },
        update: { occurrences: { increment: 1 }, runId, title: p.title },
      })
      await tx.history.create({
        data: {
          incidentId: issue.id,
          actor: 'System',
          runId,
          action: issue.occurrences === 1 ? 'OPEN' : 'REPEATED',
          note: p.title,
        },
      })
    }
    await notify(tx, org, e.id, p.title)
    return true
  })
}
export const update = z.object({
  status: z.enum(['OPEN', 'ACKNOWLEDGED', 'INVESTIGATING', 'RESOLVED', 'CLOSED']).optional(),
  note: z.string().trim().max(2000).default(''),
  assigneeId: z.string().uuid().nullable().optional(),
  escalate: z.boolean().optional(),
})
export async function change(org: string, actor: string, id: string, body: z.infer<typeof update>) {
  return db.$transaction(async (tx) => {
    const issue = await tx.incident.findFirstOrThrow({ where: { org, id } })
    const { status, note, assigneeId, escalate } = body
    if (status && !transitions[issue.status].includes(status)) throw new Fault(409, 'Invalid transition')
    if ((status === 'RESOLVED' && !note) || (!status && !note && !escalate && assigneeId === undefined))
      throw new Fault(422, 'Provide a note')
    if (assigneeId) await tx.user.findFirstOrThrow({ where: { id: assigneeId, org, active: true } })
    const time = new Date()
    const severity = escalate
      ? (
          { LOW: 'MEDIUM', MEDIUM: 'HIGH', HIGH: 'CRITICAL', CRITICAL: 'CRITICAL' } as Record<
            string,
            string
          >
        )[issue.severity]
      : issue.severity
    const refreshed = await tx.incident.update({
      where: { id, org, status: issue.status },
      data: {
        severity,
        status,
        assigneeId,
        ...(status === 'OPEN'
          ? { activeKey: issue.fingerprint, ackAt: null, resolvedAt: null, resolution: null }
          : {}),
        ...(status && status !== 'OPEN' && !issue.ackAt ? { ackAt: time } : {}),
        ...(status === 'RESOLVED' ? { resolution: note, resolvedAt: time, activeKey: null } : {}),
        history: {
          create: {
            actor,
            action:
              status || (escalate ? 'ESCALATED' : assigneeId !== undefined ? 'ASSIGNED' : 'COMMENT'),
            note,
            runId: issue.runId,
          },
        },
      },
    })
    if (escalate) await notify(tx, org, randomUUID(), 'Escalated to ' + severity + ' · ' + issue.title)
    return refreshed
  })
}
export function operations(issues: any[], runs: any[]) {
  const avg = (list: number[]) => (list.length ? list.reduce((a, b) => a + b, 0) / list.length : null)
  const elapsed = (to: string, from: string) =>
    avg(issues.filter((i) => i[to]).map((i) => Math.max(0, (+i[to] - +i[from]) / 1000)))
  const complete = runs.filter((r) => r.kind === 'ETL' && ['SUCCEEDED', 'FAILED'].includes(r.status))
  const retries = complete.filter((r) => r.attempts > 1)
  const rate = (list: any[]) =>
    list.length ? (100 * list.filter((r) => r.status === 'SUCCEEDED').length) / list.length : null
  return {
    mttd: elapsed('createdAt', 'occurredAt'),
    mtta: elapsed('ackAt', 'createdAt'),
    mttr: elapsed('resolvedAt', 'createdAt'),
    recurrence: issues.length
      ? (100 * issues.filter((i) => i.occurrences > 1).length) / issues.length
      : null,
    success: rate(complete),
    recovery: rate(retries),
  }
}
export function startEvents(io: Server) {
  let busy = false
  const smtp =
    env.SMTP_HOST &&
    nodemailer.createTransport({
      host: env.SMTP_HOST,
      port: Number(env.SMTP_PORT),
      connectionTimeout: 4000,
    })
  setInterval(async () => {
    if (busy) return
    busy = true
    try {
      for (const e of await data('GET', '/events')) {
        try {
          if (await consume(e)) io.to(e.org).emit('changed', { runId: e.run_id })
          await data('POST', '/events/' + e.id)
        } catch {
          log.warn({ eventId: e.id }, 'Event delivery deferred')
        }
      }
      if (smtp || env.ALERT_WEBHOOK)
        for (const n of await db.notification.findMany({
          where: { emailState: 'PENDING', attempts: { lt: 4 } },
          include: { user: true },
          take: 10,
        })) {
          let delivered = false
          try {
            if (smtp)
              await smtp.sendMail({
                from: 'alerts@sentinel.test',
                to: n.user.email,
                subject: 'DataSentinel notification',
                text: n.message,
              })
            if (env.ALERT_WEBHOOK?.startsWith('https://')) {
              const response = await fetch(env.ALERT_WEBHOOK, {
                method: 'POST',
                redirect: 'error',
                signal: AbortSignal.timeout(4000),
                headers: { 'content-type': 'application/json', 'idempotency-key': n.id },
                body: JSON.stringify({ message: n.message }),
              })
              if (!response.ok) throw Error()
            }
            delivered = true
          } catch {
            log.warn({ notification: n.id }, 'delivery failed')
          }
          await db.notification.update({
            where: { id: n.id },
            data: {
              attempts: { increment: 1 },
              emailState: delivered ? 'SENT' : n.attempts === 3 ? 'FAILED' : 'PENDING',
            },
          })
        }
    } catch {
      log.warn('Outbox unavailable, will retry')
    } finally {
      busy = false
    }
  }, 2500)
}
