/* Saathi service worker: caches the app shell + last good API data so the medicine list opens offline. */
const VERSION = 'saathi-v1'
const SHELL = ['/', '/index.html', '/manifest.webmanifest', '/favicon.svg', '/icon-192.png', '/icon-512.png']
const CACHEABLE_API = ['/api/medicines', '/api/me', '/api/config', '/api/readings', '/api/caregiver/summary']

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(VERSION)
    await cache.addAll(SHELL)
    try {
      // also precache the hashed JS/CSS referenced by index.html
      const html = await (await fetch('/index.html', { cache: 'no-store' })).text()
      const urls = [...html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)].map((m) => m[1])
      await Promise.all(urls.map((u) => cache.add(u).catch(() => {})))
    } catch (_) { /* offline install: shell only */ }
    self.skipWaiting()
  })())
})

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== VERSION) await caches.delete(key)
    await self.clients.claim()
  })())
})

self.addEventListener('fetch', (event) => {
  const req = event.request
  const url = new URL(req.url)
  if (req.method !== 'GET' || url.origin !== location.origin) return

  if (url.pathname.startsWith('/api/')) {
    if (!CACHEABLE_API.some((p) => url.pathname === p)) return // never cache emergencies / live data
    event.respondWith((async () => {
      const cache = await caches.open(VERSION)
      try {
        const res = await fetch(req)
        if (res.ok) cache.put(req, res.clone())
        return res
      } catch (_) {
        return (await cache.match(req)) || new Response('{"offline":true}', { status: 503, headers: { 'Content-Type': 'application/json' } })
      }
    })())
    return
  }

  if (req.mode === 'navigate') {
    event.respondWith(fetch(req).catch(async () => (await caches.match('/index.html')) || Response.error()))
    return
  }

  event.respondWith((async () => {
    const cache = await caches.open(VERSION)
    const hit = await cache.match(req)
    const refresh = fetch(req).then((res) => { if (res.ok) cache.put(req, res.clone()); return res }).catch(() => hit)
    return hit || refresh
  })())
})
