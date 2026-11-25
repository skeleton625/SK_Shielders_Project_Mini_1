// Caches lesson-content API responses so a page can render on the first frame instead of
// flashing an empty/loading state. App.vue prefetches at startup; pages read the cache
// synchronously with peekJson() and fall back to loadJson() if it is not ready yet.
const cache = new Map()

// Resolves to { ok, status, body }. Only successful responses stay cached, so a retry
// after a failure sends a fresh request.
export function loadJson(url) {
  if (!cache.has(url)) {
    const entry = {}
    entry.promise = fetch(url)
      .then(async (response) => {
        const body = await response.json().catch(() => null)
        entry.result = { ok: response.ok, status: response.status, body }
        if (!response.ok) cache.delete(url)
        return entry.result
      })
      .catch((err) => {
        cache.delete(url)
        throw err
      })
    cache.set(url, entry)
  }
  return cache.get(url).promise
}

// The cached result if the request has already finished, otherwise undefined.
export function peekJson(url) {
  return cache.get(url)?.result
}
