import test from 'node:test';
import assert from 'node:assert/strict';
import {
  normalizeCatalogFilters, catalogHref, catalogItemHref, catalogBackHref, loadCatalog, catalogOptions, catalogAttribute
} from '../src/lib/item-catalog.js';

const API = 'https://example.test/api/public/home/';
const row = (hash, extra = {}) => ({ hash, name: `Item ${hash}`, kind: 'weapons', ...extra });
const page = (extra = {}) => ({ schema_version: 1, capture_id: 7, total: 1, page: 1, page_size: 24, results: [row('1')], ...extra });
const fetcherFor = (body, ok = true, status = 200) => async () => ({ ok, status, json: async () => body });

test('filters are normalised from search params and plain objects', () => {
  const filters = normalizeCatalogFilters(new URLSearchParams('kind=armor&q=%20Fate%20&page=3&sort=bogus&tier=6'));
  assert.deepEqual(filters, { kind: 'armor', q: 'Fate', subtype: '', tier: '6', damage: '', class: '', slot: '', sort: 'name', page: '3' });
  assert.equal(normalizeCatalogFilters({ kind: 'nope' }).kind, 'weapons');
  assert.equal(normalizeCatalogFilters({ sort: 'rarity' }).sort, 'rarity');
  assert.equal(normalizeCatalogFilters({ q: 'x'.repeat(200) }).q.length, 120);
});

test('page numbers outside 1..1000 or not numeric fall back to the first page', () => {
  for (const value of ['0', '1001', '-1', 'abc', '12345', '']) assert.equal(normalizeCatalogFilters({ page: value }).page, '1');
  assert.equal(normalizeCatalogFilters({ page: '0007' }).page, '7');
  assert.equal(normalizeCatalogFilters({ page: '1000' }).page, '1000');
});

test('catalog links omit defaults and reset the page when a filter changes', () => {
  assert.equal(catalogHref({ kind: 'weapons' }, 'es'), '/items?lang=es&kind=weapons');
  assert.equal(catalogHref({ kind: 'weapons', q: 'a', page: '4' }, 'en', { page: '5' }), '/items?lang=en&kind=weapons&q=a&page=5');
  assert.equal(catalogHref({ kind: 'weapons', page: '4' }, 'es', { tier: '6' }), '/items?lang=es&kind=weapons&tier=6');
  assert.equal(catalogHref({ kind: 'weapons', sort: 'rarity' }, 'es', { sort: 'name' }), '/items?lang=es&kind=weapons');
});

test('switching kind clears kind-specific filters', () => {
  const filters = { kind: 'weapons', subtype: '9', slot: '953998645', damage: '3', class: '1', tier: '6', q: 'x' };
  assert.equal(catalogHref(filters, 'es', { kind: 'armor' }), '/items?lang=es&kind=armor&q=x&tier=6');
  assert.equal(catalogHref(filters, 'es', { kind: 'weapons' }),
    '/items?lang=es&kind=weapons&q=x&subtype=9&tier=6&damage=3&class=1&slot=953998645');
});

test('item links carry the catalog query so the detail page can return to it', () => {
  const href = catalogItemHref('42', { kind: 'armor', q: 'a b' }, 'en');
  const params = new URL(href, 'https://x.test').searchParams;
  assert.equal(new URL(href, 'https://x.test').pathname, '/items/42');
  assert.equal(params.get('lang'), 'en');
  assert.equal(params.get('catalog'), '/items?lang=en&kind=armor&q=a+b');
});

test('back links only accept same-site catalog URLs', () => {
  assert.equal(catalogBackHref('/items?lang=es&kind=armor&page=2', 'es'), '/items?lang=es&kind=armor&page=2');
  assert.equal(catalogBackHref('/items?kind=armor&sort=bogus&page=9999', 'en'), '/items?lang=en&kind=armor');
  for (const bad of [null, undefined, '', 'https://evil.test/items?x=1', '//evil.test/items?x=1', '/other?x=1', '/items?' + 'a'.repeat(1000)]) {
    assert.equal(catalogBackHref(bad, 'es'), '/items?lang=es&kind=weapons');
  }
});

test('options are localised and depend on the kind', () => {
  const weapons = catalogOptions('en', 'weapons');
  const armor = catalogOptions('es', 'armor');
  assert.equal(weapons.subtype.find((option) => option.value === '9').label, 'Hand cannon');
  assert.equal(armor.subtype.find((option) => option.value === '26').label, 'Casco');
  assert.deepEqual(weapons.slot.map((option) => option.value), ['1498876634', '2465295065', '953998645']);
  assert.equal(armor.slot.length, 5);
  assert.equal(catalogAttribute(weapons, 'tier', 6), 'Exotic');
  assert.equal(catalogAttribute(armor, 'class', '3'), 'Todas las clases');
  assert.equal(catalogAttribute(weapons, 'damage', 99), '');
  assert.equal(catalogAttribute(weapons, 'unknown', 1), '');
});

test('loadCatalog sends only non-empty normalised filters and accepts a valid page', async () => {
  let requested;
  const fetcher = async (url) => { requested = new URL(url); return { ok: true, status: 200, json: async () => page() }; };
  const result = await loadCatalog(fetcher, API, 'en', { kind: 'armor', q: 'x', sort: 'rarity', page: '2' });
  assert.equal(requested.pathname, '/api/public/items/');
  assert.equal(requested.searchParams.get('kind'), 'armor');
  assert.equal(requested.searchParams.get('q'), 'x');
  assert.equal(requested.searchParams.get('sort'), 'rarity');
  assert.equal(requested.searchParams.get('page'), '2');
  assert.equal(requested.searchParams.get('lang'), 'en');
  assert.equal(requested.searchParams.has('tier'), false);
  assert.equal(result.unavailable, false);
  assert.equal(result.invalid, false);
  assert.equal(result.catalog.total, 1);
});

test('loadCatalog rejects malformed payloads', async () => {
  const bad = [
    page({ schema_version: 2 }), page({ total: -1 }), page({ page_size: 50 }), page({ page: 0 }),
    page({ capture_id: 'x' }), page({ results: 'no' }), page({ results: Array.from({ length: 25 }, (_, i) => row(String(i + 1))) }),
    page({ results: [row('abc')] }), page({ results: [row('4294967296')] }), page({ results: [row('1', { kind: 'other' })] }),
    page({ results: [{ hash: '1', kind: 'weapons' }] })
  ];
  for (const body of bad) {
    const result = await loadCatalog(fetcherFor(body), API, 'es', {});
    assert.equal(result.catalog, null);
    assert.equal(result.unavailable, true);
  }
  assert.equal((await loadCatalog(fetcherFor(page({ capture_id: null })), API, 'es', {})).catalog.capture_id, null);
});

test('loadCatalog reports service errors and missing configuration', async () => {
  const down = await loadCatalog(fetcherFor(null, false, 500), API, 'es', {});
  assert.deepEqual(down, { catalog: null, unavailable: true, invalid: false });
  const unconfigured = await loadCatalog(fetcherFor(page()), '', 'es', {});
  assert.equal(unconfigured.unavailable, true);
});
