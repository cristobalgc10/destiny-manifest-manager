import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import { loadItemPage } from '$lib/item-detail.js';
import { catalogBackHref } from '$lib/item-catalog.js';

export async function load({ params, url, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const result = await loadItemPage(fetch, env.HOME_API_URL, params.hash, locale);
  if (result.status !== 200) error(result.status, result.status === 404 ? 'Item not found' : 'Item service unavailable');
  return { locale, item: result.item, catalogReturn: catalogBackHref(url.searchParams.get('catalog'), locale) };
}
