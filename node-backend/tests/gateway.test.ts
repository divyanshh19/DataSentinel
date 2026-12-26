import request from 'supertest'
import { app } from '../src/app'
import { db } from '../src/utils/config'
import { consume, operations } from '../src/services/incidents'
import { randomUUID } from 'crypto'
const email = randomUUID() + '@example.org',
  password = randomUUID()
let token = '',
  org = '',
  cookie = '',
  id = ''
const api = request(app)
const auth = () => ({ authorization: 'Bearer ' + token })
afterAll(async () => {
  await db.$disconnect()
})
test('tenant signup, login, rotation, rejection of old refresh cookie', async () => {
  const r = await api
    .post('/api/auth/register')
    .send({ email, password, name: 'QA', organization: 'Sentinel Test' })
    .expect(200)
  org = r.body.user.org
  expect(r.body.user.password).toBeUndefined()
  await api.post('/api/auth/login').send({ email, password: randomUUID() }).expect(401)
  const login = await api.post('/api/auth/login').send({ email, password }).expect(200)
  const old = login.headers['set-cookie'][0].split(';')[0]
  const refresh = await api.post('/api/auth/refresh').set('Cookie', old).expect(200)
  token = refresh.body.token
  cookie = refresh.headers['set-cookie'][0].split(';')[0]
  await api.post('/api/auth/refresh').set('Cookie', old).expect(401)
  await api.get('/api/users').expect(401)
})
test('gateway to processing service and role restrictions', async () => {
  const r = await api.get('/api/overview').set(auth()).expect(200)
  expect(r.body.runs).toEqual([])
  const login = { email: randomUUID() + '@example.org', password }
  await api
    .post('/api/users')
    .set(auth())
    .send({ ...login, name: 'Viewer', role: 'VIEWER' })
    .expect(201)
  const viewer = await api.post('/api/auth/login').send(login).expect(200)
  await api
    .post('/api/jobs')
    .set('authorization', 'Bearer ' + viewer.body.token)
    .send({})
    .expect(403)
  await api
    .get('/api/jobs/' + randomUUID())
    .set(auth())
    .expect(404)
})
test('deduplication, acknowledge, resolve, reopen, history', async () => {
  const event = {
    id: randomUUID(),
    run_id: randomUUID(),
    org,
    created_at: new Date().toISOString().slice(0, -1),
    payload: { title: 'No data', kind: 'VOLUME', severity: 'HIGH', pipeline_id: randomUUID() },
  }
  expect(await consume(event)).toBe(true)
  expect(await consume(event)).toBe(false)
  expect(await consume({ ...event, id: randomUUID() })).toBe(true)
  const issues = await db.incident.findMany({ where: { org } })
  expect(issues).toHaveLength(1)
  expect(issues[0].occurrences).toBe(2)
  id = issues[0].id
  const change = (status: string, note = '') =>
    api
      .patch('/api/incidents/' + id)
      .set(auth())
      .send({ status, note })
  await change('CLOSED').expect(409)
  await change('ACKNOWLEDGED').expect(200)
  await change('RESOLVED').expect(422)
  await change('RESOLVED', 'Late file recovered').expect(200)
  await change('OPEN').expect(200)
  expect(await db.history.count({ where: { incidentId: id } })).toBe(5)
  expect(operations(issues, []).recurrence).toBe(100)
})
test('logout invalidates the associated access token', async () => {
  await api.post('/api/auth/logout').set('Cookie', cookie).expect(204)
  await api.get('/api/users').set(auth()).expect(401)
})
