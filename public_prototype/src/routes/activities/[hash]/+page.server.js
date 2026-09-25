import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import { findHomeEntity, readHome } from '$lib/home-data.js';

export async function load({ url, params, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const result = await readHome(fetch, env.HOME_API_URL, locale);
  if (result.unavailable) return { locale, unavailable: true, activity: null };
  const activity = findHomeEntity(result.home, 'activities', params.hash);
  if (!activity) error(404, 'Activity not in the observed capture');
  return { locale, unavailable: false, activity };
}
