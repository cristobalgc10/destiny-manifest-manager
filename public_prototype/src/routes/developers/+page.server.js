import { env } from '$env/dynamic/private';
import { loadDeveloperPage } from '$lib/developers.js';

// The endpoint list is rendered on the server from /api/public/openapi.json (no client-side scripts).
export async function load({ url, fetch, setHeaders }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  setHeaders({ 'Cache-Control': 'public, max-age=300' });
  return { locale, ...(await loadDeveloperPage(fetch, env.HOME_API_URL, locale)) };
}
