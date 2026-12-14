import { env } from '$env/dynamic/private';
import { loadChangesList, normalizeChangesParams } from '$lib/changes.js';

export async function load({ url, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const { page } = normalizeChangesParams(url.searchParams);
  return { locale, ...(await loadChangesList(fetch, env.HOME_API_URL, locale, page)) };
}
