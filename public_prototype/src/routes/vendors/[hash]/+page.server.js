import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import { readPublic } from '$lib/public-api.js';

export async function load({ url, params, fetch }) {
  const locale = url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  let vendor = await readPublic(fetch, env.HOME_API_URL, `vendors/${params.hash}/`, locale);
  if (!vendor) {
    const found = await readPublic(fetch, env.HOME_API_URL, 'search/', locale, { q: params.hash, kind: 'vendor' });
    const definition = found?.results?.find((row) => row.hash === params.hash);
    if (definition) vendor = { ...definition, scope: 'definition', manifest_capture_id: found.capture_id, sales: [] };
  }
  if (!vendor) error(404, 'Vendor unavailable');
  return { locale, unavailable: false, vendor };
}
