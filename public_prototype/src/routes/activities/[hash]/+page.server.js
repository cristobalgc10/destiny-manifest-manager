import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import { readPublic } from '$lib/public-api.js';

export async function load({ url, params, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const day = url.searchParams.get('day');
  if (day && !/^\d{4}-\d{2}-\d{2}$/.test(day)) error(400, 'Invalid day');
  let activity = await readPublic(fetch, env.HOME_API_URL, `activities/${params.hash}/`, locale, day ? { day } : {});
  if (!activity && !day) {
    const found = await readPublic(fetch, env.HOME_API_URL, 'search/', locale, { q: params.hash, kind: 'activity' });
    const definition = found?.results?.find((row) => row.hash === params.hash);
    if (definition) activity = { ...definition, scope: 'definition', manifest_capture_id: found.capture_id, activity_hashes: [] };
  }
  if (!activity) error(404, 'Activity unavailable');
  return { locale, unavailable: false, activity };
}
