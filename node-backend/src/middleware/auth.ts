import { RequestHandler, Response, Router } from 'express'
import jwt from 'jsonwebtoken'
import bcrypt from 'bcrypt'
import { createHash, randomBytes } from 'crypto'
import { z } from 'zod'
import { db, secret, origin } from '../utils/config'
import { Fault } from '../services/data'
import { rateLimit } from 'express-rate-limit'
export const auth = Router()
const login = z.object({
  email: z.string().trim().email().max(160).toLowerCase(),
  password: z
    .string()
    .min(10)
    .refine((p) => Buffer.byteLength(p) <= 72),
})
const account = login.extend({ name: z.string().trim().min(1).max(80) })
const role = z.enum(['ADMIN', 'ENGINEER', 'VIEWER'])
export const member = {
  id: true,
  name: true,
  email: true,
  org: true,
  active: true,
  organization: { select: { name: true } },
  role: { select: { role: { select: { name: true } } } },
} as const
const hash = (value: string) => createHash('sha256').update(value).digest('hex')
const cookie = {
  httpOnly: true,
  secure: origin.startsWith('https:'),
  sameSite: 'strict' as const,
  path: '/api/auth',
}
async function issue(id: string, res: Response) {
  const user = await db.user.findUniqueOrThrow({ where: { id }, select: member })
  if (!user.active) throw new Fault(401, 'Disabled account')
  const code = randomBytes(40).toString('hex')
  const expires = new Date(Date.now() + 604800000)
  const session = await db.session.create({ data: { digest: hash(code), expires, userId: id } })
  res
    .cookie('refresh', code, { ...cookie, expires })
    .json({
      user: { ...user, role: user.role!.role.name },
      token: jwt.sign({ sub: id, sid: session.id }, secret, { expiresIn: '15m', algorithm: 'HS256' }),
    })
}
auth.use(rateLimit({ windowMs: 60000, limit: 30 }))
auth.post('/register', async (req, res) => {
  const input = account.extend({ organization: z.string().trim().min(2).max(100) }).parse(req.body)
  const user = await db.user.create({
    data: {
      ...input,
      password: await bcrypt.hash(input.password, 12),
      organization: { create: { name: input.organization } },
      role: { create: { role: { connect: { name: 'ADMIN' } } } },
    },
  })
  await issue(user.id, res)
})
auth.post('/login', async (req, res) => {
  const input = login.parse(req.body)
  const user = await db.user.findUnique({ where: { email: input.email } })
  if (!user || !(await bcrypt.compare(input.password, user.password)))
    throw new Fault(401, 'Email or password incorrect')
  await issue(user.id, res)
})
auth.post('/refresh', async (req, res) => {
  const digest = hash(req.cookies.refresh || '')
  const session = await db.session.findUnique({ where: { digest } })
  if (
    !session ||
    session.expires < new Date() ||
    !(await db.session.deleteMany({ where: { digest } })).count
  )
    throw new Fault(401, 'Please sign in')
  await issue(session.userId, res)
})
auth.post('/logout', async (req, res) => {
  await db.session.deleteMany({ where: { digest: hash(req.cookies.refresh || '') } })
  res.clearCookie('refresh', cookie).sendStatus(204)
})
export async function identify(token: string) {
  let claims: jwt.JwtPayload
  try {
    claims = jwt.verify(token, secret, { algorithms: ['HS256'] }) as jwt.JwtPayload
  } catch {
    throw new Fault(401, 'Session expired')
  }
  const session = await db.session.findUnique({
    where: { id: claims.sid },
    include: { user: { select: member } },
  })
  if (!session || session.expires < new Date() || !session.user.active || session.user.id !== claims.sub)
    throw new Fault(401, 'Session ended')
  return { ...session.user, role: session.user.role!.role.name }
}
export const authenticate: RequestHandler = async (req, res, next) => {
  const user = await identify(req.headers.authorization?.replace(/^Bearer /, '') || '')
  res.locals.user = user
  if (req.method !== 'GET')
    await db.audit.create({
      data: {
        org: user.org,
        actor: user.id,
        action: req.method + ' ' + req.path.slice(0, 135),
        correlation: res.locals.cid,
      },
    })
  next()
}
export const allow =
  (...roles: string[]): RequestHandler =>
  (_req, res, next) =>
    roles.includes(res.locals.user.role) ? next() : next(new Fault(403, 'Insufficient permissions'))
export const admin = allow('ADMIN')
export const engineer = allow('ADMIN', 'ENGINEER')
export const users = Router()
users.get('/', async (req, res) => {
  const list = await db.user.findMany({ where: { org: res.locals.user.org }, select: member })
  res.json(list.map((u) => ({ ...u, role: u.role?.role.name })))
})
users.post('/', admin, async (req, res) => {
  const input = account.extend({ role }).parse(req.body)
  const user = await db.user.create({
    data: {
      ...input,
      org: res.locals.user.org,
      password: await bcrypt.hash(input.password, 12),
      role: { create: { role: { connect: { name: input.role } } } },
    },
  })
  res.status(201).json({ id: user.id })
})
users.patch('/:id', admin, async (req, res) => {
  const input = z.object({ role, active: z.boolean() }).parse(req.body)
  const { org, id } = res.locals.user
  if (id === req.params.id) throw new Fault(409, 'Cannot change own privileges')
  await db.user.update({
    where: { id: String(req.params.id), org },
    data: {
      active: input.active,
      role: { update: { role: { connect: { name: input.role } } } },
      sessions: { deleteMany: {} },
    },
  })
  res.sendStatus(204)
})
