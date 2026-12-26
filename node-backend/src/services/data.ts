import axios from 'axios'
import { env, serviceKey } from '../utils/config'
import { randomUUID } from 'node:crypto'
export class Fault extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
  }
}
export async function data(
  method: string,
  path: string,
  org = '',
  body?: unknown,
  correlation: string = randomUUID(),
  key?: string,
) {
  for (let attempt = 0; ; attempt++) {
    try {
      return (
        await axios({
          baseURL: env.INTERNAL_URL || 'http://127.0.0.1:8000',
          url: path,
          method,
          data: body,
          timeout: 15000,
          maxRedirects: 0,
          headers: {
            'x-service-key': serviceKey,
            'x-org': org,
            'x-correlation-id': correlation,
            'idempotency-key': key,
          },
        })
      ).data
    } catch (error) {
      if (!axios.isAxiosError(error)) throw error
      if (error.response && error.response.status < 500) {
        const detail = error.response.data?.detail
        throw new Fault(
          error.response.status,
          typeof detail === 'string' ? detail : 'Invalid data request',
        )
      }
      if (attempt >= 2 || (method !== 'GET' && !key)) throw new Fault(503, 'Data service unavailable')
      await new Promise((resolve) => setTimeout(resolve, 200 * 2 ** attempt))
    }
  }
}
