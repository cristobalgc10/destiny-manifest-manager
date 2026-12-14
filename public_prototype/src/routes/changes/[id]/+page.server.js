import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import { loadChangesDetail } from '$lib/changes.js';

export async function load({ url, params, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const result = await loadChangesDetail(fetch, env.HOME_API_URL, params.id, locale, url.searchParams);
  if (result.status !== 200) error(result.status, result.status === 404 ? 'Update not found' : 'Updates unavailable');
  return { locale, detail: result.detail };
}
