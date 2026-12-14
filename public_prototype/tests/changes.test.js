import test from 'node:test';
import assert from 'node:assert/strict';
import { changesHref, loadChangesDetail, loadChangesList, normalizeChangesParams, vendorSummary } from '../src/lib/changes.js';

const API = 'http://127.0.0.1:18097/api/public/home/';
const counts = { added: 1, modified: 2, removed: 0, reappeared: 3 };
const reply = (data, status = 200) => async () => ({ ok: status < 400, status, json: async () => data });
const detail = (extra = {}) => ({
  schema_version: 1, capture: { id: 7, version: 'v7', detected_at: '2026-01-01T00:00:00+00:00', baseline: false, reimport: false }, counts, kind: '',
  page: 1, page_size: 50, total: 6,
  results: [{ hash: '12', kind: 'added', type: 'DestinyInventoryItemDefinition', name: 'Arma', icon: '', item_type: 'Cañón', tier: 5, tier_name: 'Legendary' }],
  ...extra
});

test('normalizeChangesParams keeps only allow-listed kinds and bounded pages', () => {
  assert.deepEqual(normalizeChangesParams(new URLSearchParams('kind=added&page=3')), { kind: 'added', page: '3' });
  assert.deepEqual(normalizeChangesParams(new URLSearchParams('kind=evil&page=0')), { kind: '', page: '1' });
  assert.deepEqual(normalizeChangesParams({ kind: 'removed', page: '1001' }), { kind: 'removed', page: '1' });
  assert.deepEqual(normalizeChangesParams(new URLSearchParams('page=007')), { kind: '', page: '7' });
});

test('changesHref carries lang, resets the page on kind change and drops defaults', () => {
  const capture = { id: 7, params: { kind: 'added', page: '4' } };
  assert.equal(changesHref('es', capture, { kind: 'removed' }), '/changes/7?lang=es&kind=removed');
  assert.equal(changesHref('en', capture, { page: '5' }), '/changes/7?lang=en&kind=added&page=5');
  assert.equal(changesHref('es', capture, { kind: '' }), '/changes/7?lang=es');
  assert.equal(changesHref('es', { id: 7 }), '/changes/7?lang=es');
});

test('loadChangesList validates the envelope and the per-kind counts', async () => {
  let requested;
  const ok = { schema_version: 1, page: 1, page_size: 20, total: 1, archive_started_at: '2025-01-01T00:00:00+00:00', archive_version: 'v1', archive_capture_id: 1, results: [{ id: 7, version: 'v7', detected_at: 'x', counts, vendor_counts: counts }] };
  const result = await loadChangesList(async (url) => { requested = url; return reply(ok)(); }, API, 'en', '2');
  assert.equal(requested, 'http://127.0.0.1:18097/api/public/changes/?lang=en&page=2');
  assert.equal(result.unavailable, false);
  assert.equal(result.list.results[0].id, 7);
  const broken = await loadChangesList(reply({ ...ok, results: [{ id: 7, version: 'v7', counts: { added: 1 } }] }), API, 'es');
  assert.deepEqual(broken, { list: null, unavailable: true });
  assert.equal((await loadChangesList(reply({}, 503), API, 'es')).unavailable, true);
  assert.equal((await loadChangesList(reply(ok), '', 'es')).unavailable, true);
});

test('loadChangesDetail builds the query, validates and maps statuses', async () => {
  let requested;
  const params = new URLSearchParams('kind=modified&page=2&junk=1');
  const ok = await loadChangesDetail(async (url) => { requested = url; return reply(detail())(); }, API, '7', 'es', params);
  assert.equal(requested, 'http://127.0.0.1:18097/api/public/changes/7/?lang=es&kind=modified&page=2');
  assert.equal(ok.status, 200);
  assert.equal(ok.detail.capture.id, 7);
  await loadChangesDetail(async (url) => { requested = url; return reply(detail())(); }, API, '7', 'es', new URLSearchParams('kind=bad'));
  assert.equal(requested, 'http://127.0.0.1:18097/api/public/changes/7/?lang=es&page=1');
  assert.equal((await loadChangesDetail(reply({}, 404), API, '7', 'es', {})).status, 404);
  assert.equal((await loadChangesDetail(reply({}, 500), API, '7', 'es', {})).status, 503);
  assert.equal((await loadChangesDetail(reply(detail({ results: [{ hash: 'x', kind: 'added', name: '' }] })), API, '7', 'es', {})).status, 503);
  assert.equal((await loadChangesDetail(async () => { throw Error('no call'); }, API, 'abc', 'es', {})).status, 404);
});

test('vendorSummary lists only non-zero kinds with singular and plural forms', () => {
  assert.equal(vendorSummary({ added: 0, modified: 2, removed: 0, reappeared: 0 }, 'es'), '2 vendedores modificados');
  assert.equal(vendorSummary({ added: 1, modified: 1, removed: 0, reappeared: 0 }, 'es'), '1 vendedor añadido · 1 vendedor modificado');
  assert.equal(vendorSummary({ added: 0, modified: 2, removed: 1, reappeared: 0 }, 'en'), '2 vendors modified · 1 vendor removed');
  assert.equal(vendorSummary({ added: 0, modified: 0, removed: 0, reappeared: 0 }, 'es'), '');
  assert.equal(vendorSummary(undefined, 'es'), '');
});

test('loadChangesDetail requires the baseline flag', async () => {
  const noFlag = detail({ capture: { id: 7, version: 'v7', detected_at: 'x' } });
  assert.equal((await loadChangesDetail(reply(noFlag), API, '7', 'es', {})).status, 503);
});
