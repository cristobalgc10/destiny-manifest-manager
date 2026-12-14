import test from 'node:test';
import assert from 'node:assert/strict';
import { atomDate, changesEntries, loadChangesFeed, loadVendorFeed, renderAtom, validVendorHash, vendorEntries, xmlText } from '../src/lib/feeds.js';
import { changesFeedResponse, vendorFeedResponse } from '../src/lib/feeds.js';

const ORIGIN = 'https://db.example.org';
const API = 'http://127.0.0.1:8097/api/public/home/';
const counts = { added: 1, modified: 2, removed: 0, reappeared: 3 };

test('xmlText escapes markup and drops characters XML 1.0 forbids', () => {
  assert.equal(xmlText('a<b>&"\'\u0000\u000B\u001Fz'), 'a&lt;b&gt;&amp;&quot;&apos;z');
  assert.equal(xmlText(null), '');
});

test('atomDate only accepts real dates', () => {
  assert.equal(atomDate('2026-03-04T10:00:00+01:00'), '2026-03-04T09:00:00.000Z');
  assert.equal(atomDate('nope'), null);
  assert.equal(atomDate(5), null);
});

test('renderAtom escapes every field, skips bad dates and caps at 30 entries', () => {
  const entries = Array.from({ length: 40 }, (_, i) => ({ id: `urn:${i}`, title: `T${i}`, link: `${ORIGIN}/x?a=1&b=2`, updated: '2026-03-04T10:00:00Z', summary: 's' }));
  entries.unshift({ id: 'bad', title: 'bad', link: 'x', updated: 'zzz', summary: '' });
  entries[1] = { id: 'i"d', title: '<script>&', link: `${ORIGIN}/x?a=1&b=2`, updated: '2026-03-05T10:00:00Z', summary: ']]> <b>' };
  const xml = renderAtom({ origin: ORIGIN, locale: 'en', selfPath: '/feeds/changes.xml', alternate: '/changes', title: 'A & B', subtitle: '<s>', entries });
  assert.match(xml, /^<\?xml version="1.0" encoding="UTF-8"\?>\n<feed xmlns="http:\/\/www.w3.org\/2005\/Atom" xml:lang="en">/);
  assert.equal((xml.match(/<entry>/g) ?? []).length, 30);
  assert.ok(!xml.includes('bad'));
  assert.ok(!xml.includes('<script>') && !xml.includes('<b>'));
  assert.match(xml, /<title>&lt;script&gt;&amp;<\/title>/);
  assert.match(xml, /<id>i&quot;d<\/id>/);
  assert.match(xml, /href="https:\/\/db.example.org\/x\?a=1&amp;b=2"/);
  assert.match(xml, /<title>A &amp; B<\/title>/);
  assert.match(xml, /rel="self" type="application\/atom\+xml" href="https:\/\/db.example.org\/feeds\/changes.xml\?lang=en"/);
  assert.match(xml, /<updated>2026-03-05T10:00:00.000Z<\/updated><link rel="self"/);
});

test('empty feed is still valid with a fallback updated date', () => {
  const xml = renderAtom({ origin: ORIGIN, locale: 'es', selfPath: '/feeds/changes.xml', alternate: '/changes', title: 't', subtitle: 's', entries: [], now: new Date('2026-01-01T00:00:00Z') });
  assert.match(xml, /<updated>2026-01-01T00:00:00.000Z<\/updated>/);
  assert.ok(!xml.includes('<entry>'));
});

test('changes and vendor entries link to site pages with escaped day query', () => {
  const [change] = changesEntries(ORIGIN, 'es', [{ id: 7, version: 'v7 <1>', detected_at: '2026-03-04T10:00:00Z', counts, vendor_counts: { added: 0, modified: 1, removed: 0, reappeared: 0 } }]);
  assert.equal(change.link, `${ORIGIN}/changes/7`);
  assert.match(change.summary, /Añadidos 1 · Modificados 2 · Eliminados 0 · Reaparecidos 3 · 1 vendedor modificado/);
  const [day] = vendorEntries(ORIGIN, 'en', '2190858386', 'Xûr', [{ reset_day: '2026-03-06', observed_at: '2026-03-06T18:00:00Z', sale_count: 1, location: 'EDZ', sources: ['vendors/public'] }]);
  assert.equal(day.link, `${ORIGIN}/vendors/2190858386?day=2026-03-06&lang=en`);
  assert.match(day.summary, /1 observed offer · EDZ · Public source/);
  const xml = renderAtom({ origin: ORIGIN, locale: 'en', selfPath: '/feeds/xur.xml', alternate: '/vendors/2190858386', title: 'x', subtitle: 's', entries: [day] });
  assert.match(xml, /day=2026-03-06&amp;lang=en/);
});

const json = (body, status = 200) => ({ ok: status === 200, status, json: async () => body });
const changesList = (n, total, page = 1) => ({ schema_version: 1, page, page_size: 20, total, archive_started_at: null, archive_version: null, archive_capture_id: null,
  results: Array.from({ length: n }, (_, i) => ({ id: 100 - i - (page - 1) * 20, version: `v${i}`, detected_at: '2026-03-04T10:00:00Z', counts, vendor_counts: counts })) });

test('changes feed reads two pages and limits to 30', async () => {
  const urls = [];
  const fetcher = async (url) => { urls.push(url); return json(url.includes('page=2') ? changesList(20, 45, 2) : changesList(20, 45)); };
  const results = await loadChangesFeed(fetcher, API, 'es');
  assert.equal(results.length, 30);
  assert.equal(urls.length, 2);
  const response = await changesFeedResponse(fetcher, API, ORIGIN, 'es');
  assert.equal(response.headers.get('Cache-Control'), 'public, max-age=900');
  assert.match(response.headers.get('Content-Type'), /^application\/atom\+xml/);
  assert.equal((await response.text()).match(/<entry>/g).length, 30);
});

test('changes feed degrades to 503 without caching when the API is down', async () => {
  const response = await changesFeedResponse(async () => { throw new Error('down'); }, API, ORIGIN, 'es');
  assert.equal(response.status, 503);
  assert.equal(response.headers.get('Cache-Control'), 'no-store');
});

test('vendor feed validates the hash, maps 404 and uses history', async () => {
  assert.ok(validVendorHash('2190858386') && !validVendorHash('4294967296') && !validVendorHash('../1') && !validVendorHash(''));
  assert.deepEqual(await loadVendorFeed(async () => { throw new Error('no'); }, API, 'abc', 'es'), { status: 404 });
  assert.equal((await loadVendorFeed(async () => json({}, 404), API, '12', 'es')).status, 404);
  const fetcher = async (url) => url.includes('/history/')
    ? json({ schema_version: 1, total: 1, results: [{ reset_day: '2026-03-06', observed_at: '2026-03-06T18:00:00Z', sale_count: 3, location: '', sources: [] }] })
    : json({ name: 'Xûr & co' });
  const response = await vendorFeedResponse(fetcher, API, ORIGIN, '2190858386', 'es', '/feeds/xur.xml');
  const xml = await response.text();
  assert.match(xml, /Universo Destiny · Xûr &amp; co/);
  assert.match(xml, /<title>Xûr &amp; co · 2026-03-06<\/title>/);
  assert.match(xml, /href="https:\/\/db.example.org\/feeds\/xur.xml"/);
  const down = await vendorFeedResponse(async (url) => (url.includes('/history/') ? json({}, 500) : json({ name: 'x' })), API, ORIGIN, '12', 'es');
  assert.equal(down.status, 503);
});
