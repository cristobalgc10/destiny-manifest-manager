import { env } from '$env/dynamic/private';
import { env as publicEnv } from '$env/dynamic/public';
import { indexNames, renderIndex } from '$lib/sitemap.js';

// Degrades to an index with a single child per section (still valid XML, short cache) while the API is down.
export async function GET({ fetch }) {
  const { names, degraded } = await indexNames(fetch, env.HOME_API_URL);
  return new Response(renderIndex(publicEnv.PUBLIC_SITE_ORIGIN, names), {
    headers: { 'Content-Type': 'application/xml; charset=utf-8', 'Cache-Control': degraded ? 'public, max-age=60' : 'public, max-age=3600' }
  });
}
