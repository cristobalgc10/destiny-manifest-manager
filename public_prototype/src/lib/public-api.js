export async function readPublic(fetcher, homeApiUrl, path, locale, params = {}) {
  if (!homeApiUrl) return null;
  try {
    const base = new URL(homeApiUrl);
    if (!['http:', 'https:'].includes(base.protocol) || !base.pathname.endsWith('/api/public/home/')) return null;
    const url = new URL(path, new URL('../', base));
    url.searchParams.set('lang', locale);
    for (const [key, value] of Object.entries(params)) url.searchParams.set(key, String(value));
    const internal = base.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(base.hostname);
    const response = await fetcher(url.toString(), {
      signal: AbortSignal.timeout(5000),
      ...(internal ? { headers: { 'X-Forwarded-Proto': 'https' } } : {})
    });
    return response.ok ? await response.json() : null;
  } catch {
    return null;
  }
}
