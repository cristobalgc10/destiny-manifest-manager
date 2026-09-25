export async function readHome(fetcher, apiUrl, locale) {
  if (!apiUrl) return { unavailable: true, home: null };
  try {
    const url = new URL(apiUrl);
    if (!['http:', 'https:'].includes(url.protocol)) return { unavailable: true, home: null };
    url.searchParams.set('lang', locale);
    const response = await fetcher(url.toString(), { signal: AbortSignal.timeout(4000) });
    if (!response.ok) return { unavailable: true, home: null };
    const home = await response.json();
    if (home?.schema_version !== 1 || !Array.isArray(home.activities) ||
        !Array.isArray(home.vendors) || !Array.isArray(home.sources)) {
      return { unavailable: true, home: null };
    }
    return { unavailable: false, home };
  } catch {
    return { unavailable: true, home: null };
  }
}

export function findHomeEntity(home, kind, hash) {
  if (!['activities', 'vendors'].includes(kind)) return null;
  return home?.[kind]?.find((row) => row.hash === hash) ?? null;
}
