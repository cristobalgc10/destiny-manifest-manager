import { env } from '$env/dynamic/private';
import { readPublic } from '$lib/public-api.js';

export async function load({ url, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const requested = url.searchParams.get('month');
  const month = requested && /^\d{4}-(0[1-9]|1[0-2])$/.test(requested) ? requested : new Date().toISOString().slice(0, 7);
  const calendar = await readPublic(fetch, env.HOME_API_URL, 'calendar/', locale, { month });
  return { locale, month, calendar };
}
