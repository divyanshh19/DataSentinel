import dotenv from 'dotenv'
import { PrismaClient } from '@prisma/client'
import pino from 'pino'
dotenv.config({ path: '../.env' })
export const db = new PrismaClient()
export const log = pino({
  level: process.env.NODE_ENV === 'test' ? 'silent' : 'info',
  redact: ['password', 'token', 'headers', 'body'],
})
export const env = process.env
export function required(key: string) {
  const value = env[key]
  if (!value || value.length < 32) throw Error('Configure ' + key)
  return value
}
export const secret = required('JWT_SECRET')
export const serviceKey = required('SERVICE_KEY')
export const origin = env.ORIGIN || 'http://localhost:5173'
