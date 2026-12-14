import { env } from '$env/dynamic/private';
import { env as publicEnv } from '$env/dynamic/public';
import { error } from '@sveltejs/kit';
import { dataEntries, pageEntries, parseSitemapName, readSitemapSection, renderUrlset } from '$lib/sitemap.js';

const headers = { 'Content-Type': 'application/xml; charset=utf-8', 'Cache-Control': 'public, max-age=3600' };

export async function GET({ params, fetch }) {
  const parsed = parseSitemapName(params.name);
  if (!parsed) error(404, 'Sitemap not found');
  const origin = publicEnv.PUBLIC_SITE_ORIGIN;
  if (parsed.section === 'pages') return new Response(renderUrlset(pageEntries(origin)), { headers });
  const data = await readSitemapSection(fetch, env.HOME_API_URL, parsed.section, parsed.page);
  // A failed read must not be cached or mistaken by crawlers for an empty sitemap.
  if (!data) return new Response('Sitemap temporarily unavailable', { status: 503, headers: { 'Retry-After': '300', 'Cache-Control': 'no-store', 'Content-Type': 'text/plain; charset=utf-8' } });
  return new Response(renderUrlset(dataEntries(origin, parsed.section, data.results)), { headers });
}
