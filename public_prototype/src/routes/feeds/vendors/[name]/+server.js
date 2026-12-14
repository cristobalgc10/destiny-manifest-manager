import { env } from '$env/dynamic/private';
import { env as publicEnv } from '$env/dynamic/public';
import { error } from '@sveltejs/kit';
import { validVendorHash, vendorFeedResponse } from '$lib/feeds.js';

export async function GET({ params, url, fetch }) {
  const hash = /^(\d{1,10})\.xml$/.exec(params.name)?.[1];
  if (!hash || !validVendorHash(hash)) error(404, 'Feed not found');
  return vendorFeedResponse(fetch, env.HOME_API_URL, publicEnv.PUBLIC_SITE_ORIGIN, hash, url.searchParams.get('lang') === 'en' ? 'en' : 'es');
}
