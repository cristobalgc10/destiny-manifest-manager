import test from 'node:test';
import assert from 'node:assert/strict';
import { dataEntries, escapeXml, indexNames, pageEntries, parseSitemapName, readSitemapSection, renderIndex, renderUrlset, sitemapName } from '../src/lib/sitemap.js';

const API = 'http://127.0.0.1:18097/api/public/home/';
const section = (total, results = []) => ({ schema_version: 1, section: 'x', page: 1, page_size: 40000, total, results });
const respond = (data) => async () => ({ ok: !!data, status: data ? 200 : 503, json: async () => data });

test('parseSitemapName accepts only known sections and rejects traversal', () => {
  assert.deepEqual(parseSitemapName('pages.xml'), { section: 'pages', page: 1 });
  assert.deepEqual(parseSitemapName('items-3.xml'), { section: 'items', page: 3 });
  assert.deepEqual(parseSitemapName('vendors.xml'), { section: 'vendors', page: 1 });
  assert.deepEqual(parseSitemapName('changes-2.xml'), { section: 'changes', page: 2 });
  for (const bad of ['items.xml', 'pages-2.xml', 'users.xml', 'items-0.xml', '../items-1.xml', 'items-1.xml.bak', 'items-12345.xml', '']) assert.equal(parseSitemapName(bad), null, bad);
  assert.equal(sitemapName('items', 1), 'items-1.xml');
  assert.equal(sitemapName('vendors', 1), 'vendors.xml');
  assert.equal(sitemapName('vendors', 2), 'vendors-2.xml');
});

test('urlset entries carry es/en/x-default alternates and lastmod', () => {
  const xml = renderUrlset(dataEntries('https://example.org', 'items', [{ hash: '42', lastmod: '2026-01-02' }, { hash: '43', lastmod: null }]));
  assert.match(xml, /^<\?xml version="1.0" encoding="UTF-8"\?>/);
  assert.match(xml, /xmlns:xhtml="http:\/\/www.w3.org\/1999\/xhtml"/);
  assert.match(xml, /<loc>https:\/\/example.org\/items\/42<\/loc><lastmod>2026-01-02<\/lastmod>/);
  assert.match(xml, /hreflang="en" href="https:\/\/example.org\/items\/42\?lang=en"/);
  assert.match(xml, /hreflang="x-default" href="https:\/\/example.org\/items\/42"/);
  assert.equal(xml.split('<url>').length - 1, 2);
  assert.equal(xml.split('<lastmod>').length - 1, 1);
});

test('static pages escape ampersands in query URLs and the index lists children', () => {
  const xml = renderUrlset(pageEntries(''));
  assert.match(xml, /<loc>https:\/\/db.universodestiny.com\/items\?kind=armor<\/loc>/);
  assert.match(xml, /href="https:\/\/db.universodestiny.com\/items\?kind=armor&amp;lang=en"/);
  assert.equal(escapeXml(`<a href="x">&'</a>`), '&lt;a href=&quot;x&quot;&gt;&amp;&apos;&lt;/a&gt;');
  const index = renderIndex('', ['pages.xml', 'items-1.xml']);
  assert.match(index, /<sitemapindex xmlns="http:\/\/www.sitemaps.org\/schemas\/sitemap\/0.9">/);
  assert.match(index, /<loc>https:\/\/db.universodestiny.com\/sitemaps\/items-1.xml<\/loc>/);
});

test('readSitemapSection validates the API shape', async () => {
  const ok = section(1, [{ hash: '5', lastmod: '2026-01-01' }]);
  assert.equal((await readSitemapSection(respond(ok), API, 'items', 1)).total, 1);
  assert.equal(await readSitemapSection(respond(section(1, [{ hash: "5'", lastmod: null }])), API, 'items', 1), null);
  assert.equal(await readSitemapSection(respond(section(1, [{ hash: '5', lastmod: 'yesterday' }])), API, 'items', 1), null);
  assert.equal(await readSitemapSection(respond(null), API, 'items', 1), null);
  assert.equal(await readSitemapSection(respond(ok), '', 'items', 1), null);
});

test('indexNames paginates by total and degrades to one child per section when the API is down', async () => {
  const urls = [];
  const fetcher = async (url) => {
    urls.push(url);
    const total = url.includes('/items/') ? 90000 : 3;
    return { ok: true, status: 200, json: async () => section(total) };
  };
  const result = await indexNames(fetcher, API);
  assert.deepEqual(result.names, ['pages.xml', 'items-1.xml', 'items-2.xml', 'items-3.xml', 'vendors.xml', 'activities.xml', 'changes.xml']);
  assert.equal(result.degraded, false);
  assert.ok(urls.some((url) => url.includes('/api/public/sitemap/items/?lang=es&page=1')));
  const down = await indexNames(respond(null), API);
  assert.deepEqual(down.names, ['pages.xml', 'items-1.xml', 'vendors.xml', 'activities.xml', 'changes.xml']);
  assert.equal(down.degraded, true);
});
