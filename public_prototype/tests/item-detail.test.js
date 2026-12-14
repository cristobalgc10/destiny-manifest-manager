import test from 'node:test';
import assert from 'node:assert/strict';
import * as detail from '../src/lib/item-detail.js';

const { loadItemPage, sourcePresentation, sourceHref } = detail;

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

test('overview tabs expose advantages only when the item has configuration', () => {
  assert.equal(typeof detail.itemTabs, 'function');
  assert.equal(typeof detail.itemTabFromHash, 'function');
  assert.deepEqual(detail.itemTabs({ stats: [], sockets: [], perks: [], context: {}, sources: [] }),
    ['summary', 'versions', 'sources']);
  assert.deepEqual(detail.itemTabs({ sockets: [{ initial: { name: 'Lupine Rounds' } }], perks: [] }),
    ['summary', 'perks', 'versions', 'sources']);
  assert.equal(detail.itemTabFromHash('#evolution'), 'versions');
  assert.equal(detail.itemTabFromHash('#configuration'), 'perks');
  assert.equal(detail.itemTabFromHash('#sources'), 'sources');
  assert.equal(detail.itemTabFromHash('#unknown'), 'summary');
});

test('complete lore gets its own tab and direct link; items without lore do not', () => {
  assert.deepEqual(detail.itemTabs({ context: { lore: 'Historia completa' } }),
    ['summary', 'lore', 'versions', 'sources']);
  assert.deepEqual(detail.itemTabs({ description: 'Texto breve', context: {} }),
    ['summary', 'versions', 'sources']);
  assert.equal(detail.itemTabFromHash('#lore'), 'lore');
});

test('overview keeps real nonzero stats and separates counts from percentage bars', () => {
  assert.equal(typeof detail.summaryStats, 'function');
  const stats = detail.summaryStats({ stats: [
    { hash: '3614673599', name: 'Radio', value: 90, display_maximum: 100 },
    { hash: '3871231066', name: 'Cargador', value: 1, display_maximum: 100 },
    { hash: '4284893193', name: 'Disparos por minuto', value: 15, display_maximum: 100 },
    { hash: '1480404414', name: 'Ataque', value: 0, display_maximum: 100 },
    { hash: '123', name: '123', value: 50, display_maximum: 100 }
  ] });
  assert.deepEqual(stats.bars.map(({ name, value }) => [name, value]), [['Radio', 90]]);
  assert.deepEqual(stats.metrics.map(({ name, value }) => [name, value]), [['Cargador', 1], ['Disparos por minuto', 15]]);
});

test('overview shows only real initial perks and prioritizes observed sources', () => {
  assert.equal(typeof detail.summaryPerks, 'function');
  assert.equal(typeof detail.summarySources, 'function');
  const perks = detail.summaryPerks({
    perks: [{ hash: '1', name: '1', description: '' }],
    sockets: [{ initial: { name: 'Munición lupina', description: 'Rastrea enemigos.' } },
      { initial: null }, { initial: { name: 'Caza en grupo', description: 'Ayuda al equipo.' } }]
  });
  assert.deepEqual(perks.map(({ name }) => name), ['Munición lupina', 'Caza en grupo']);
  const sources = detail.summarySources([
    { type: 'manifest_vendor_catalog', name: 'Shaw Han' },
    { type: 'collectible_hint', text: 'Aventura Y los lobos alzan el vuelo' },
    { type: 'observed_vendor', name: 'Xûr', current_cycle: true }
  ]);
  assert.deepEqual(sources.map(({ type }) => type), ['observed_vendor', 'collectible_hint']);
  assert.equal(detail.summarySources([
    { type: 'collectible_hint', text: 'Pista' },
    { type: 'observed_activity_reward', name: 'Actividad', observed_at: '2026-09-28T17:01:00Z' }
  ])[0].type, 'observed_activity_reward');
});

test('related components follow exact socket references without repeating initial entries', () => {
  assert.equal(typeof detail.relatedComponents, 'function');
  const related = detail.relatedComponents({ sockets: [
    { initial: { hash: '1' }, reusable: [{ hash: '1', name: 'Inicial' }, { hash: '2', name: 'Diseño', icon: '/2.jpg' }] },
    { initial: null, reusable: [{ hash: '2', name: 'Diseño', icon: '/2.jpg' }, { hash: '3', name: 'Catalizador', icon: '/3.jpg' }] }
  ] });
  assert.deepEqual(related.map(({ hash }) => hash), ['2', '3']);
});

test('armor overview favors fixed intrinsic entry over empty mod sockets', () => {
  const perks = detail.summaryPerks({ sockets: [
    { initial: { name: 'Modificador vacío' }, possible_count: 24 },
    { initial: { name: 'Diseño predeterminado' }, possible_count: 341 },
    { initial: { name: 'Evasión de Luz', description: 'Mejora la evasión.' }, possible_count: 1 }
  ] });
  assert.deepEqual(perks.map(({ name }) => name), ['Evasión de Luz']);
});

test('source overview lists a seller once while full acquisition keeps offer variants', () => {
  const sources = [
    { type: 'observed_vendor', vendor_hash: '219', name: 'Xûr', index: 85, current_cycle: true },
    { type: 'observed_vendor', vendor_hash: '219', name: 'Xûr', index: 86, current_cycle: true },
    { type: 'collectible_hint', text: 'Concentración de armadura excepcional' }
  ];
  assert.deepEqual(detail.summarySources(sources).map(({ type }) => type), ['observed_vendor', 'collectible_hint']);
  assert.equal(sources.length, 3);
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

import { sourcePresentation as presentSource } from '../src/lib/item-detail.js';

test('vendor sources reported unavailable are not presented as observed offers', () => {
  const source = { type: 'observed_vendor', availability: { status: 'unavailable' } };
  assert.equal(presentSource({ ...source, current_cycle: true }, 'es'), 'No disponible en este vendedor');
  assert.equal(presentSource({ ...source, current_cycle: false }, 'es'), 'No disponible en este vendedor en esa captura');
  assert.equal(presentSource({ ...source, current_cycle: true }, 'en'), 'Unavailable from this vendor');
  assert.equal(presentSource({ ...source, current_cycle: false }, 'en'), 'Unavailable from this vendor in that capture');
  assert.equal(presentSource({ type: 'observed_vendor', current_cycle: true, availability: { status: 'available' } }, 'en'), 'Offer observed now');
  assert.equal(presentSource({ type: 'observed_vendor', current_cycle: false }, 'es'), 'Oferta observada anteriormente');
});
