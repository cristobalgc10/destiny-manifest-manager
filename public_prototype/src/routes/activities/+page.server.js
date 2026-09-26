import { env } from '$env/dynamic/private';
import { readPublic } from '$lib/public-api.js';

export async function load({ url, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const page = Math.max(1, Number(url.searchParams.get('page')) || 1);
  const directory = await readPublic(fetch, env.HOME_API_URL, 'activities/', locale, { page });
  return { locale, page, directory };
}
