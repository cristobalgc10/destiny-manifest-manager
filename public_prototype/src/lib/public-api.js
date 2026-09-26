export async function readPublicResult(fetcher, homeApiUrl, path, locale, params = {}) {
  if (!homeApiUrl) return { status: 503, data: null };
  try {
    const base = new URL(homeApiUrl);
    if (!['http:', 'https:'].includes(base.protocol) || !base.pathname.endsWith('/api/public/home/')) return { status: 503, data: null };
    const url = new URL(path, new URL('../', base));
    url.searchParams.set('lang', locale);
    for (const [key, value] of Object.entries(params)) url.searchParams.set(key, String(value));
    const internal = base.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(base.hostname);
    const response = await fetcher(url.toString(), {
      signal: AbortSignal.timeout(5000),
      ...(internal ? { headers: { 'X-Forwarded-Proto': 'https' } } : {})
    });
    return response.ok ? { status: response.status ?? 200, data: await response.json() }
      : { status: response.status === 404 ? 404 : 503, data: null };
  } catch {
    return { status: 503, data: null };
  }
}

export async function readPublic(fetcher, homeApiUrl, path, locale, params = {}) {
  return (await readPublicResult(fetcher, homeApiUrl, path, locale, params)).data;
}
