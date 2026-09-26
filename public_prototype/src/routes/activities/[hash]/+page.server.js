import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import { readPublic } from '$lib/public-api.js';

export async function load({ url, params, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  let activity = await readPublic(fetch, env.HOME_API_URL, `activities/${params.hash}/`, locale);
  if (!activity) {
    const found = await readPublic(fetch, env.HOME_API_URL, 'search/', locale, { q: params.hash, kind: 'activity' });
    const definition = found?.results?.find((row) => row.hash === params.hash);
    if (definition) activity = { ...definition, scope: 'definition', activity_hashes: [] };
  }
  if (!activity) error(404, 'Activity unavailable');
  return { locale, unavailable: false, activity };
}
