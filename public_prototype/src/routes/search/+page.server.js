import { env } from '$env/dynamic/private';
import { readPublic } from '$lib/public-api.js';

export async function load({ url, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const q = (url.searchParams.get('q') ?? '').trim();
  const kind = ['item', 'activity', 'vendor'].includes(url.searchParams.get('kind')) ? url.searchParams.get('kind') : '';
  const result = q.length >= 2 ? await readPublic(fetch, env.HOME_API_URL, 'search/', locale, { q, kind }) : null;
  return { locale, q, kind, result };
}
