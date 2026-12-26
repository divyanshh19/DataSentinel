import { useState, ReactNode, createContext, useContext } from 'react'
import { ChevronLeft, ChevronRight, ArrowUpDown, Inbox } from 'lucide-react'
export { Button as B } from './ui/button'
export const Console = createContext<any>({})
export const useApp = () => useContext(Console)
export function fmt(n: any, suffix = '') {
  return n == null ? '—' : Number(n).toLocaleString('en-US', { maximumFractionDigits: 2 }) + suffix
}
export function date(s: string) {
  return s
    ? new Date(s.endsWith('Z') ? s : s + 'Z').toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })
    : '—'
}
export function Tag({ value }: { value: string }) {
  return <span className={'tag ' + value}>{value?.replaceAll('_', ' ').toLowerCase()}</span>
}
export function Panel({
  title,
  children,
  action,
  className = '',
}: {
  title: string
  children: ReactNode
  action?: ReactNode
  className?: string
}) {
  return (
    <section className={'panel ' + className}>
      <header>
        <h3>{title}</h3>
        {action}
      </header>
      {children}
    </section>
  )
}
export function Empty({ text = 'No results yet' }) {
  return (
    <div className="empty">
      <Inbox size={27} />
      {text}
    </div>
  )
}
export function Table({
  rows,
  fields,
  limit = 8,
}: {
  rows: any[]
  fields: Record<string, string | ((r: any) => ReactNode)>
  limit?: number
}) {
  const [page, go] = useState(0),
    [sort, set] = useState(''),
    [reverse, flip] = useState(false)
  const names = Object.keys(fields)
  const ordered = sort
    ? [...rows].sort(
        (a, b) =>
          String(a[sort]).localeCompare(String(b[sort]), 'en', { numeric: true }) * (reverse ? -1 : 1),
      )
    : rows
  if (!rows.length) return <Empty />
  const current = Math.min(page, Math.ceil(rows.length / limit) - 1)
  return (
    <>
      <div className="overflow-x-auto">
        <table>
          <thead>
            <tr>
              {names.map((k) => (
                <th key={k}>
                  {typeof fields[k] === 'string' ? (
                    <button
                      onClick={() => {
                        set(String(fields[k]))
                        flip(sort === fields[k] && !reverse)
                      }}
                    >
                      {k}
                      <ArrowUpDown size={12} />
                    </button>
                  ) : (
                    k
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ordered.slice(current * limit, (current + 1) * limit).map((r, i) => (
              <tr key={r.id || i}>
                {Object.entries(fields).map(([k, f]) => (
                  <td key={k}>{typeof f === 'function' ? f(r) : String(r[f] ?? '—')}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > limit && (
        <footer>
          <span>
            {current * limit + 1}–{Math.min((current + 1) * limit, rows.length)} of {rows.length}
          </span>
          <button aria-label="Previous" disabled={!current} onClick={() => go(current - 1)}>
            <ChevronLeft />
          </button>
          <button
            aria-label="Next"
            disabled={(current + 1) * limit >= rows.length}
            onClick={() => go(current + 1)}
          >
            <ChevronRight />
          </button>
        </footer>
      )}
    </>
  )
}
export const values = (form: HTMLFormElement) => Object.fromEntries(new FormData(form).entries())
export function Json({ value }: { value: any }) {
  return <pre>{JSON.stringify(value, null, 2)}</pre>
}
