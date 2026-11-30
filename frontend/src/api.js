// Thin fetch layer + offline outbox + live WebSocket. Everything goes through /api (nginx / vite proxy).
const BASE = '/api'
const OUTBOX = 'saathi.outbox'

export class NetError extends Error {}
export class HttpError extends Error {
  constructor(status, body) { super(`HTTP ${status}`); this.status = status; this.body = body }
}

const tzOffset = () => String(-new Date().getTimezoneOffset())

async function request(path, opts = {}, timeoutMs = 6000) {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), timeoutMs)
  try {
    const res = await fetch(BASE + path, {
      ...opts,
      headers: { 'Content-Type': 'application/json', 'X-TZ-Offset': tzOffset(), ...(opts.headers || {}) },
      signal: ctrl.signal,
    })
    if ([502, 503, 504].includes(res.status)) throw new NetError('server unreachable')
    if (!res.ok) throw new HttpError(res.status, await res.json().catch(() => ({})))
    return await res.json()
  } catch (e) {
    if (e instanceof HttpError || e instanceof NetError) throw e
    throw new NetError(e.message || 'network error')
  } finally {
    clearTimeout(timer)
  }
}

export const get = (path) => request(path)
export const post = (path, body = {}) => request(path, { method: 'POST', body: JSON.stringify(body) })

// ---- offline outbox: manual actions are kept on the phone and sent later ----
const readBox = () => { try { return JSON.parse(localStorage.getItem(OUTBOX) || '[]') } catch { return [] } }
const writeBox = (items) => { try { localStorage.setItem(OUTBOX, JSON.stringify(items)) } catch { /* storage full or blocked */ } }
export const outboxSize = () => readBox().length

/** POST that never loses a medicine/reading: if the network is down it is queued locally. */
export async function postQueued(path, body) {
  try {
    return { data: await post(path, body), queued: false }
  } catch (e) {
    if (!(e instanceof NetError)) throw e
    writeBox([...readBox(), { path, body, ts: Date.now() }])
    return { data: null, queued: true }
  }
}

export async function flushOutbox() {
  const items = readBox()
  if (!items.length) return 0
  let sent = 0
  for (let i = 0; i < items.length; i++) {
    try {
      await post(items[i].path, items[i].body)
      sent++
    } catch (e) {
      if (e instanceof NetError) { writeBox(items.slice(i)); return sent } // still offline: keep the rest, in order
      // HttpError: the server rejected it for good, so drop it
    }
  }
  writeBox([])
  return sent
}

// ---- live socket with auto-reconnect ----
export function openLive(role, onMessage, onStatus) {
  let ws, closed = false, retry = 0, ping
  const connect = () => {
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    try { ws = new WebSocket(`${proto}://${location.host}${BASE}/caregiver/live?role=${role}`) } catch { return schedule() }
    ws.onopen = () => {
      retry = 0; onStatus(true)
      ping = setInterval(() => ws.readyState === 1 && ws.send('ping'), 20000)
    }
    ws.onmessage = (e) => { try { onMessage(JSON.parse(e.data)) } catch { /* ignore malformed */ } }
    ws.onclose = () => { clearInterval(ping); onStatus(false); schedule() }
    ws.onerror = () => ws.close()
  }
  const schedule = () => { if (!closed) setTimeout(connect, Math.min(1000 * 2 ** retry++, 10000)) }
  connect()
  return () => { closed = true; clearInterval(ping); ws && ws.close() }
}
