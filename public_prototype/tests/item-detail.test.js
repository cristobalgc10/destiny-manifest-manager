import test from 'node:test';
import assert from 'node:assert/strict';
import { loadItemPage, itemSections, sourcePresentation, sourceHref } from '../src/lib/item-detail.js';

const api = 'http://127.0.0.1:18097/api/public/home/';

test('all item hashes use the same public v2 endpoint', async () => {
  const paths = [];
  for (const hash of ['253843484', '1298672084', '2283894334']) {
    const result = await loadItemPage(async (url) => {
      paths.push(url);
      return { ok: true, status: 200, json: async () => ({ schema_version: 2, hash, name: 'Objeto', stats: [], sockets: [], perks: [], sources: [], context: {} }) };
    }, api, hash, 'es');
    assert.equal(result.status, 200);
    assert.equal(result.item.hash, hash);
  }
  assert.deepEqual(paths.map((url) => new URL(url).pathname), [
    '/api/public/items/253843484/', '/api/public/items/1298672084/', '/api/public/items/2283894334/'
  ]);
});

test('item loader keeps 404 distinct from service outage', async () => {
  const missing = await loadItemPage(async () => ({ ok: false, status: 404 }), api, '77', 'es');
  const outage = await loadItemPage(async () => ({ ok: false, status: 500 }), api, '77', 'es');
  assert.equal(missing.status, 404);
  assert.equal(outage.status, 503);
});

test('invalid hash stops before fetch and v1 response is rejected', async () => {
  assert.equal((await loadItemPage(() => { throw Error('unexpected'); }, api, '4294967296', 'es')).status, 400);
  assert.equal((await loadItemPage(async () => ({ ok: true, status: 200, json: async () => ({ schema_version: 1 }) }), api, '77', 'es')).status, 503);
});

test('section navigation follows data instead of empty placeholders', () => {
  assert.deepEqual(itemSections({ stats: [], sockets: [], perks: [], context: {}, sources: [] }),
    ['sources', 'evolution', 'raw']);
  assert.deepEqual(itemSections({ stats: [{ value: 5 }], sockets: [{}], perks: [], context: { lore: 'Historia' }, sources: [] }),
    ['sources', 'stats', 'configuration', 'context', 'evolution', 'raw']);
});

test('source labels keep observation distinct from possibility', () => {
  assert.equal(sourcePresentation({ type: 'observed_vendor', current_cycle: true }, 'es'), 'Oferta observada ahora');
  assert.equal(sourcePresentation({ type: 'observed_vendor', current_cycle: false }, 'es'), 'Oferta observada anteriormente');
  assert.equal(sourcePresentation({ type: 'manifest_vendor_catalog' }, 'es'), 'Figura en el catálogo del Manifest');
  assert.equal(sourcePresentation({ type: 'manifest_activity_reward' }, 'es'), 'Recompensa posible según el Manifest');
});

test('observed vendor links retain their historical day and language', () => {
  assert.equal(sourceHref({ url: '/vendors/7?day=2026-09-27' }, 'es'),
    '/vendors/7?day=2026-09-27&lang=es');
  assert.equal(sourceHref({ url: '/activities/8' }, 'en'), '/activities/8?lang=en');
});
