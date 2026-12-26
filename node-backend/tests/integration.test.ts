import request from 'supertest'
import { randomUUID } from 'crypto'
import { io } from 'socket.io-client'
import { app } from '../src/app'
import { db } from '../src/utils/config'

const api = request(app)
const account = {
  email: randomUUID() + '@example.org',
  password: randomUUID(),
  name: 'Automated QA',
  organization: 'Integration',
}
let token = '',
  org = '',
  dataset = '',
  pipe = '',
  job = ''
const headers = () => ({ authorization: 'Bearer ' + token })
beforeAll(async () => {
  const response = await api.post('/api/auth/register').send(account).expect(200)
  token = response.body.token
  org = response.body.user.org
})
afterAll(async () => {
  await db.$disconnect()
})
test('manage organization, preferences, member permissions and audit', async () => {
  await api.patch('/api/organization').set(headers()).send({ name: 'Warehouse' }).expect(204)
  await api.put('/api/preferences').set(headers()).send({ email: false }).expect(204)
  const member = await api
    .post('/api/users')
    .set(headers())
    .send({ ...account, email: randomUUID() + '@example.org', role: 'ENGINEER' })
    .expect(201)
  await api
    .patch('/api/users/' + member.body.id)
    .set(headers())
    .send({ role: 'VIEWER', active: false })
    .expect(204)
  const members = await api.get('/api/users').set(headers()).expect(200)
  expect(members.body.find((m: any) => m.role === 'VIEWER').active).toBe(false)
  expect(await db.audit.count({ where: { org } })).toBeGreaterThan(2)
  await api.get('/health').expect(200)
  await api.get('/metrics').expect(200)
  await api.get('/api/benchmarks').set(headers()).expect(200)
})
test('reject file type, upload CSV, create and edit a rule, queue validation', async () => {
  await api
    .post('/api/datasets')
    .set(headers())
    .attach('file', Buffer.from('hello'), 'notes.txt')
    .expect(415)
  const upload = await api
    .post('/api/datasets')
    .set(headers())
    .attach('file', Buffer.from('id,amount\n1,0\n2,15\n3,25'), 'test.csv')
    .expect(201)
  dataset = upload.body.id
  const rule = { field: 'amount', kind: 'RANGE', value: '1,100', dataset_id: dataset }
  const created = await api.post('/api/rules').set(headers()).send(rule).expect(201)
  await api
    .put('/api/rules/' + created.body.id)
    .set(headers())
    .send({ ...rule, value: '5,100' })
    .expect(200)
  const pipeline = await api
    .post('/api/pipelines')
    .set(headers())
    .send({ dataset_id: dataset, name: 'Sales test' })
    .expect(201)
  pipe = pipeline.body.id
  const run = await api
    .post('/api/jobs')
    .set(headers())
    .set('Idempotency-Key', 'once')
    .send({ pipeline_id: pipe })
    .expect(202)
  job = run.body.id
  const next = await api
    .post('/api/jobs')
    .set(headers())
    .set('Idempotency-Key', 'once')
    .send({ pipeline_id: pipe })
    .expect(202)
  expect(next.body.id).toBe(job)
  for (let i = 0; i < 40; i++) {
    const state = await api
      .get('/api/jobs/' + job)
      .set(headers())
      .expect(200)
    if (state.body.status === 'SUCCEEDED') break
    await new Promise((resolve) => setTimeout(resolve, 250))
  }
  const rows = await api
    .get('/api/jobs/' + job + '/rejected')
    .set(headers())
    .expect(200)
  expect(rows.body).toHaveLength(1)
  expect(rows.body[0].raw.amount).toBe('0')
})
test('persist snapshots and render correct download types', async () => {
  for (const kind of ['rejected', 'profile', 'pipeline', 'quality', 'schema']) {
    const report = await api.post('/api/reports').set(headers()).send({ runId: job, kind }).expect(201)
    const path = '/api/reports/' + report.body.id
    const csv = await api
      .get(path + '/csv')
      .set(headers())
      .expect(200)
    expect(csv.text).toContain('generated_at')
    const json = await api
      .get(path + '/json')
      .set(headers())
      .expect(200)
    expect(json.body.runId).toBe(job)
    if (kind === 'quality') {
      const pdf = await api
        .get(path + '/pdf')
        .set(headers())
        .expect(200)
      expect(pdf.body.toString('ascii', 0, 4)).toBe('%PDF')
      expect(json.body.payload.data.failed).toBe(1)
    }
  }
  const list = await api.get('/api/reports').set(headers()).expect(200)
  expect(list.body).toHaveLength(5)
  await api.post('/api/notifications/read').set(headers()).expect(204)
})
test('live Socket.IO reconnect receives tenant completion and persisted state', async () => {
  const socket = io(process.env.GATEWAY_URL || 'http://127.0.0.1:3000', {
    autoConnect: false,
    auth: { token },
    transports: ['websocket'],
  })
  const connect = () =>
    new Promise<void>((resolve, reject) => {
      socket.once('connect_error', reject)
      socket.once('connect', resolve)
      socket.connect()
    })
  try {
    await connect()
    socket.disconnect()
    await connect()
    const events: string[] = []
    socket.on('changed', (e) => events.push(e.runId))
    const response = await api.post('/api/jobs').set(headers()).send({ pipeline_id: pipe }).expect(202)
    for (let i = 0; i < 60 && !events.includes(response.body.id); i++)
      await new Promise((r) => setTimeout(r, 250))
    expect(events).toContain(response.body.id)
    const overview = await api.get('/api/overview').set(headers()).expect(200)
    expect(overview.body.incidents.length).toBeGreaterThan(0)
    expect(overview.body.runs[0].status).toBe('SUCCEEDED')
  } finally {
    socket.disconnect()
  }
})
