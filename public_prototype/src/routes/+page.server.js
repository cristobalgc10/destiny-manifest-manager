import { env } from '$env/dynamic/private';
import { readHome } from '$lib/home-data.js';

export async function load({ url, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  return { locale, ...(await readHome(fetch, env.HOME_API_URL, locale)) };
}
