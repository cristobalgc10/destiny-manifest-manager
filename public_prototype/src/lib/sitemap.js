import { localizedUrl, siteOrigin } from './seo.js';
import { readPublicResult } from './public-api.js';

export const SITEMAP_SECTIONS = ['pages', 'items', 'vendors', 'activities', 'changes'];
export const MAX_URLS = 50000;
const API_SECTIONS = { items: '/items/', vendors: '/vendors/', activities: '/activities/', changes: '/changes/' };

// Public pages that do not depend on API data: [path, query].
export const STATIC_PAGES = [
  ['/', {}], ['/items', {}], ['/items', { kind: 'armor' }], ['/vendors', {}], ['/activities', {}],
  ['/calendar', {}], ['/changes', {}], ['/search', {}]
];

export function escapeXml(value) {
  return String(value).replace(/[<>&'"]/g, (char) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', "'": '&apos;', '"': '&quot;' })[char]);
}

/** "pages.xml" -> { section: 'pages', page: 1 }; "items-2.xml" -> { section: 'items', page: 2 }; otherwise null. */
export function parseSitemapName(name) {
  const match = /^([a-z]+?)(?:-([1-9]\d{0,3}))?\.xml$/.exec(String(name));
  if (!match || !SITEMAP_SECTIONS.includes(match[1])) return null;
  const page = match[2] ? Number(match[2]) : 1;
  if (match[1] === 'pages' && page !== 1) return null;
  if (match[1] === 'items' && !match[2]) return null;
  return { section: match[1], page };
}

export function sitemapName(section, page) {
  if (section === 'items' || page > 1) return `${section}-${page}.xml`;
  return `${section}.xml`;
}

export function urlEntry(origin, path, query = {}, lastmod = '') {
  const alternates = [['es', 'es'], ['en', 'en'], ['x-default', 'es']]
    .map(([hreflang, locale]) => `<xhtml:link rel="alternate" hreflang="${hreflang}" href="${escapeXml(localizedUrl(origin, path, locale, query))}"/>`).join('');
  return `<url><loc>${escapeXml(localizedUrl(origin, path, 'es', query))}</loc>${lastmod ? `<lastmod>${escapeXml(lastmod)}</lastmod>` : ''}${alternates}</url>`;
}

export function renderUrlset(entries) {
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">${entries.slice(0, MAX_URLS).join('')}</urlset>\n`;
}

export function renderIndex(origin, names) {
  const base = siteOrigin(origin);
  return `<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${names.map((name) => `<sitemap><loc>${escapeXml(`${base}/sitemaps/${name}`)}</loc></sitemap>`).join('')}</sitemapindex>\n`;
}

export function pageEntries(origin) {
  return STATIC_PAGES.map(([path, query]) => urlEntry(origin, path, query));
}

export function dataEntries(origin, section, results) {
  return results.map((row) => urlEntry(origin, `${API_SECTIONS[section]}${row.hash}`, {}, row.lastmod ?? ''));
}

/** Reads one page of hashes. Returns null when the API is unavailable or answers an unexpected shape. */
export async function readSitemapSection(fetcher, apiUrl, section, page) {
  const { data } = await readPublicResult(fetcher, apiUrl, `sitemap/${section}/`, 'es', { page });
  const valid = data?.schema_version === 1 && Number.isSafeInteger(data.total) && data.total >= 0 &&
    Number.isInteger(data.page_size) && data.page_size > 0 && Array.isArray(data.results) &&
    data.results.every((row) => /^\d{1,16}$/.test(row?.hash) && (row.lastmod == null || /^\d{4}-\d{2}-\d{2}$/.test(row.lastmod)));
  return valid ? data : null;
}

/** Child sitemap names for the index. `degraded` is true when some totals could not be read. */
export async function indexNames(fetcher, apiUrl) {
  const sections = Object.keys(API_SECTIONS);
  const reads = await Promise.all(sections.map((section) => readSitemapSection(fetcher, apiUrl, section, 1)));
  const names = ['pages.xml'];
  sections.forEach((section, index) => {
    const data = reads[index];
    const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
    for (let page = 1; page <= pages; page += 1) names.push(sitemapName(section, page));
  });
  return { names, degraded: reads.some((data) => !data) };
}
