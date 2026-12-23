import { env } from '$env/dynamic/public';
import { siteOrigin } from '$lib/seo.js';

export function GET() {
  const body = ['User-agent: *', 'Allow: /', 'Disallow: /admin/', 'Disallow: /api/', 'Disallow: /*?*day=', '',
    'User-agent: Reflectionbot', 'User-agent: ElevenlabsCrawler', 'Disallow: /', '',
    `Sitemap: ${siteOrigin(env.PUBLIC_SITE_ORIGIN)}/sitemap.xml`, ''].join('\n');
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'public, max-age=3600' } });
}
