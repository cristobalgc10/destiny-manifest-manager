import { env } from '$env/dynamic/private';
import { env as publicEnv } from '$env/dynamic/public';
import { changesFeedResponse } from '$lib/feeds.js';

export async function GET({ url, fetch }) {
  return changesFeedResponse(fetch, env.HOME_API_URL, publicEnv.PUBLIC_SITE_ORIGIN, url.searchParams.get('lang') === 'en' ? 'en' : 'es');
}
