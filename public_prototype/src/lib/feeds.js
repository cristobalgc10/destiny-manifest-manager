import { escapeXml } from './sitemap.js';
import { localizedUrl, siteOrigin } from './seo.js';
import { readPublicResult } from './public-api.js';
import { loadChangesList, vendorSummary } from './changes.js';
import { vendorSourceSummary } from './vendor-detail.js';

export const FEED_LIMIT = 30;
export const XUR_HASH = '2190858386';
export const FEED_CACHE = 'public, max-age=900';
const CONTROL = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g;

/** Text for an XML node or attribute: characters that XML 1.0 forbids are dropped, the rest is escaped. */
export function xmlText(value) {
  return escapeXml(String(value ?? '').replace(CONTROL, ''));
}

/** RFC 3339 timestamp, or null when the value is not a real date. */
export function atomDate(value) {
  const time = typeof value === 'string' ? Date.parse(value) : NaN;
  return Number.isFinite(time) ? new Date(time).toISOString() : null;
}

export function validVendorHash(value) {
  return /^\d{1,10}$/.test(String(value)) && Number(value) <= 4294967295;
}

/** entries: [{ id, title, link, updated, summary }]; entries with an invalid date are dropped. */
export function renderAtom({ origin, locale, selfPath, alternate, title, subtitle, entries, now = new Date() }) {
  const base = siteOrigin(origin);
  const lang = locale === 'en' ? 'en' : 'es';
  const rows = entries.map((entry) => ({ ...entry, updated: atomDate(entry.updated) })).filter((entry) => entry.updated).slice(0, FEED_LIMIT);
  const self = localizedUrl(base, selfPath, lang);
  const updated = rows.map((entry) => entry.updated).sort().at(-1) ?? now.toISOString();
  const items = rows.map((entry) => `<entry><id>${xmlText(entry.id)}</id><title>${xmlText(entry.title)}</title>` +
    `<link rel="alternate" type="text/html" href="${xmlText(entry.link)}"/><updated>${entry.updated}</updated>` +
    `<summary type="text">${xmlText(entry.summary)}</summary></entry>`).join('');
  return `<?xml version="1.0" encoding="UTF-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="${lang}">` +
    `<id>${xmlText(self)}</id><title>${xmlText(title)}</title><subtitle>${xmlText(subtitle)}</subtitle><updated>${updated}</updated>` +
    `<link rel="self" type="application/atom+xml" href="${xmlText(self)}"/>` +
    `<link rel="alternate" type="text/html" href="${xmlText(localizedUrl(base, alternate, lang))}"/>` +
    `<author><name>Universo Destiny</name></author><generator>Universo Destiny</generator>${items}</feed>\n`;
}

function countsLine(counts, labels) {
  return ['added', 'modified', 'removed', 'reappeared'].map((kind) => `${labels[kind]} ${counts[kind]}`).join(' · ');
}

export function changesEntries(origin, locale, results) {
  const es = locale !== 'en';
  const labels = es ? { added: 'Añadidos', modified: 'Modificados', removed: 'Eliminados', reappeared: 'Reaparecidos' }
    : { added: 'Added', modified: 'Modified', removed: 'Removed', reappeared: 'Reappeared' };
  return results.map((row) => {
    const vendors = vendorSummary(row.vendor_counts, es ? 'es' : 'en');
    return { id: localizedUrl(origin, `/changes/${row.id}`, locale), title: `${es ? 'Actualización' : 'Update'} ${row.version}`,
      link: localizedUrl(origin, `/changes/${row.id}`, locale), updated: row.detected_at,
      summary: [countsLine(row.counts, labels), vendors].filter(Boolean).join(' · ') };
  });
}

export function vendorEntries(origin, locale, hash, name, results) {
  const es = locale !== 'en';
  return results.map((row) => {
    const link = localizedUrl(origin, `/vendors/${hash}`, locale, { day: row.reset_day });
    const offers = es ? `${row.sale_count} ${row.sale_count === 1 ? 'oferta observada' : 'ofertas observadas'}`
      : `${row.sale_count} ${row.sale_count === 1 ? 'observed offer' : 'observed offers'}`;
    return { id: link, title: `${name} · ${row.reset_day}`, link, updated: row.observed_at,
      summary: [offers, row.location, vendorSourceSummary(row.sources ?? [], es ? 'es' : 'en')].filter(Boolean).join(' · ') };
  });
}

/** Last FEED_LIMIT real updates. Returns null while the API is unavailable. */
export async function loadChangesFeed(fetcher, apiUrl, locale) {
  const first = (await loadChangesList(fetcher, apiUrl, locale, '1')).list;
  if (!first) return null;
  let results = first.results;
  if (results.length < FEED_LIMIT && first.total > first.page_size) {
    const second = (await loadChangesList(fetcher, apiUrl, locale, '2')).list;
    if (!second) return null;
    results = [...results, ...second.results];
  }
  return results.slice(0, FEED_LIMIT);
}

const validDay = (value) => /^\d{4}-\d{2}-\d{2}$/.test(value ?? '');

/** { status: 200, name, results } | { status: 404 | 503 }. */
export async function loadVendorFeed(fetcher, apiUrl, hash, locale) {
  if (!validVendorHash(hash)) return { status: 404 };
  const detail = await readPublicResult(fetcher, apiUrl, `vendors/${hash}/`, locale);
  if (detail.status === 404) return { status: 404 };
  if (!detail.data) return { status: 503 };
  const firstPage = await readPublicResult(fetcher, apiUrl, `vendors/${hash}/history/`, locale, { page: 1 });
  const first = firstPage.data;
  const valid = (data) => data?.schema_version === 1 && Array.isArray(data.results) && Number.isSafeInteger(data.total) &&
    data.results.every((row) => validDay(row?.reset_day) && Number.isSafeInteger(row.sale_count));
  if (!valid(first)) return { status: firstPage.status === 404 ? 404 : 503 };
  let results = first.results;
  if (results.length < FEED_LIMIT && first.total > results.length) {
    const second = (await readPublicResult(fetcher, apiUrl, `vendors/${hash}/history/`, locale, { page: 2 })).data;
    if (!valid(second)) return { status: 503 };
    results = [...results, ...second.results];
  }
  const name = typeof detail.data.name === 'string' && detail.data.name ? detail.data.name : hash;
  return { status: 200, name, results: results.slice(0, FEED_LIMIT) };
}

const headers = { 'Content-Type': 'application/atom+xml; charset=utf-8', 'Cache-Control': FEED_CACHE };
const failure = (status) => new Response(status === 404 ? 'Feed not found' : 'Feed temporarily unavailable', {
  status, headers: { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'no-store', ...(status === 503 ? { 'Retry-After': '300' } : {}) } });

export async function changesFeedResponse(fetcher, apiUrl, origin, locale) {
  const results = await loadChangesFeed(fetcher, apiUrl, locale);
  if (!results) return failure(503);
  const es = locale !== 'en';
  return new Response(renderAtom({ origin, locale, selfPath: '/feeds/changes.xml', alternate: '/changes',
    title: es ? 'Universo Destiny · Actualizaciones del Manifest' : 'Universo Destiny · Manifest updates',
    subtitle: es ? 'Objetos añadidos, modificados, eliminados y reaparecidos en cada actualización de Destiny 2.' : 'Items added, modified, removed and reappeared in every Destiny 2 update.',
    entries: changesEntries(origin, locale, results) }), { headers });
}

export async function vendorFeedResponse(fetcher, apiUrl, origin, hash, locale, selfPath = `/feeds/vendors/${hash}.xml`) {
  const feed = await loadVendorFeed(fetcher, apiUrl, hash, locale);
  if (feed.status !== 200) return failure(feed.status);
  const es = locale !== 'en';
  return new Response(renderAtom({ origin, locale, selfPath, alternate: `/vendors/${hash}`,
    title: `Universo Destiny · ${feed.name}`,
    subtitle: es ? 'Ofertas observadas del vendedor tras cada reinicio diario.' : 'Observed vendor offers after each daily reset.',
    entries: vendorEntries(origin, locale, hash, feed.name, feed.results) }), { headers });
}
