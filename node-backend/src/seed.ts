import { db, env } from './utils/config'
import bcrypt from 'bcrypt'
async function seed() {
  for (const name of ['ADMIN', 'ENGINEER', 'VIEWER'])
    await db.role.upsert({ where: { name }, create: { name }, update: {} })
  if (env.DEMO_PASSWORD && env.NODE_ENV !== 'production') {
    const email = 'admin@sentinel.test'
    await db.user.upsert({
      where: { email },
      update: {},
      create: {
        email,
        name: 'Alex Morgan',
        password: await bcrypt.hash(env.DEMO_PASSWORD, 12),
        organization: { create: { name: 'Northstar Commerce' } },
        role: { create: { role: { connect: { name: 'ADMIN' } } } },
      },
    })
  }
}
seed().finally(() => db.$disconnect())
