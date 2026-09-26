import { env } from '$env/dynamic/private';
import { readPublic } from '$lib/public-api.js';
import { getItem } from '$lib/items.js';

export async function load({ params, url, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  if (getItem(params.hash)) return { locale, generic: false };
  const item = await readPublic(fetch, env.HOME_API_URL, `items/${params.hash}/`, locale);
  return { locale, generic: true, item };
}
