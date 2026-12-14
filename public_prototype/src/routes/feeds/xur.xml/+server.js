import { env } from '$env/dynamic/private';
import { env as publicEnv } from '$env/dynamic/public';
import { XUR_HASH, vendorFeedResponse } from '$lib/feeds.js';

export async function GET({ url, fetch }) {
  return vendorFeedResponse(fetch, env.HOME_API_URL, publicEnv.PUBLIC_SITE_ORIGIN, XUR_HASH, url.searchParams.get('lang') === 'en' ? 'en' : 'es', '/feeds/xur.xml');
}
