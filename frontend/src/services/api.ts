import axios from 'axios'
export const api = axios.create({ baseURL: '/api', timeout: 60000 })
let token = ''
let refreshing: Promise<any> | null = null
export const access = () => token
export function session(data: any) {
  token = data?.token || ''
  return data?.user || null
}
export function refresh() {
  return (refreshing ??= api
    .post('/auth/refresh')
    .then((r) => session(r.data))
    .catch(() => session(null))
    .finally(() => {
      refreshing = null
    }))
}
api.interceptors.request.use((c) => {
  if (token) c.headers.Authorization = 'Bearer ' + token
  return c
})
api.interceptors.response.use(
  (r) => r,
  async (e) => {
    const c = e.config
    if (e.response?.status === 401 && !c.url.startsWith('/auth') && !c.retried) {
      c.retried = true
      if (await refresh()) return api.request(c)
      window.dispatchEvent(new Event('expired'))
    }
    throw e
  },
)
export function failure(e: any) {
  return e.response?.data?.error || e.message || 'Request failed'
}
export async function download(path: string, filename: string) {
  const response = await api.get(path, { responseType: 'blob' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(response.data)
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 5000)
}
