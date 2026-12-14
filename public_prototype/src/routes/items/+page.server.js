import { env } from '$env/dynamic/private';
import { loadCatalog, normalizeCatalogFilters } from '$lib/item-catalog.js';

export async function load({ url, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const filters = normalizeCatalogFilters(url.searchParams);
  return { locale, filters, ...await loadCatalog(fetch, env.HOME_API_URL, locale, filters) };
}
