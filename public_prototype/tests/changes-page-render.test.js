import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createRenderer } from './support/render-svelte.js';

const DETAIL = '/src/routes/changes/[id]/+page.svelte';
const LIST = '/src/routes/changes/+page.svelte';
let renderer;
before(async () => { renderer = await createRenderer(); });
after(async () => { await renderer.close(); });

const counts = { added: 2, modified: 1, removed: 0, reappeared: 120 };
const row = (hash, extra = {}) => ({ hash: String(hash), kind: 'added', type: 'DestinyInventoryItemDefinition',
  name: `Objeto ${hash}`, icon: `https://www.bungie.net/common/i${hash}.jpg`, item_type: 'Cañón de mano', tier: 5, tier_name: 'Legendary', ...extra });
const detail = (locale, results, extra = {}, params = {}) => ({
  locale, params,
  detail: { schema_version: 1, capture: { id: 7, version: 'v7.1', detected_at: '2026-03-04T10:00:00+00:00', baseline: false, reimport: false }, counts, vendor_counts: { added: 0, modified: 2, removed: 0, reappeared: 0 }, kind: '',
    page: 1, page_size: 50, total: 123, results, ...extra }
});

test('detail page renders item cards linking to /items with lang, tabs with counts and pagination', async () => {
  const result = await renderer.render(DETAIL, detail('es', [row(101), row(202, { kind: 'removed', name: 'Mala <b>arma</b>', icon: '' })]));
  const body = result.body;
  assert.equal((body.match(/<a class="search-result"/g) ?? []).length, 2);
  assert.match(body, /href="\/items\/101\?lang=es"/);
  assert.match(body, /href="\/items\/202\?lang=es"/);
  assert.match(body, /<strong>Objeto 101<\/strong>/);
  assert.ok(!body.includes('<b>arma</b>'), 'names are escaped');
  assert.match(body, /Cañón de mano · Legendary/);
  assert.match(body, /changes-badge removed">Eliminados/);
  assert.match(body, /<h1>Actualización v7.1<\/h1>/);
  assert.match(body, /Todos \(123\)/);
  assert.match(body, /href="\/changes\/7\?lang=es&amp;kind=reappeared"[^>]*>Reaparecidos \(120\)/);
  assert.match(body, /Página <strong>1<\/strong> de 3/);
  assert.match(body, /rel="next"[^>]*>Siguiente/);
  assert.ok(!body.includes('rel="prev"'));
  assert.match(body, /href="\/changes\?lang=es"/);
});

test('detail page filter and English copy', async () => {
  const result = await renderer.render(DETAIL, detail('en', [row(5)], { kind: 'added', total: 2, page: 1 }, { kind: 'added', page: '1' }));
  const body = result.body;
  assert.match(body, /<h1>Update v7\.1<\/h1>/);
  assert.match(body, /aria-current="page"[^>]*>Added \(2\)/);
  assert.match(body, /href="\/items\/5\?lang=en"/);
  assert.ok(!body.includes('rel="next"'));
  assert.ok(!body.includes('Eliminados'));
});

test('detail page pagination keeps the kind filter and empty state', async () => {
  const page2 = await renderer.render(DETAIL, detail('es', [row(1)], { kind: 'reappeared', total: 120, page: 2 }, { kind: 'reappeared', page: '2' }));
  assert.match(page2.body, /href="\/changes\/7\?lang=es&amp;kind=reappeared" rel="prev"/);
  assert.match(page2.body, /href="\/changes\/7\?lang=es&amp;kind=reappeared&amp;page=3" rel="next"/);
  const empty = await renderer.render(DETAIL, detail('es', [], { kind: 'removed', total: 0 }, { kind: 'removed', page: '1' }));
  assert.match(empty.body, /No hay objetos con este tipo de cambio/);
  assert.ok(!empty.body.includes('class="search-result"'));
});

test('detail head carries title, description, canonical, hreflang, Open Graph and twitter tags', async () => {
  const { head } = await renderer.render(DETAIL, detail('en', [row(5)], { kind: 'added', total: 2 }, { kind: 'added', page: '1' }));
  assert.match(head, /<title>Update v7\.1: Added \| Universo Destiny<\/title>/);
  assert.match(head, /<meta name="description" content="Destiny 2 Manifest changes in update v7\.1: 2 items added/);
  assert.match(head, /<link rel="canonical" href="https:\/\/db\.universodestiny\.com\/changes\/7\?kind=added&amp;lang=en"/);
  assert.match(head, /hreflang="es" href="https:\/\/db\.universodestiny\.com\/changes\/7\?kind=added"/);
  assert.match(head, /hreflang="x-default"/);
  assert.match(head, /property="og:title" content="Update v7\.1: Added \| Universo Destiny"/);
  assert.match(head, /property="og:url"/);
  assert.match(head, /property="og:image" content="https:\/\/db\.universodestiny\.com\/brand\/universo-destiny-og\.png"/);
  assert.match(head, /property="og:locale" content="en_GB"/);
  assert.match(head, /property="og:site_name" content="Universo Destiny"/);
  assert.match(head, /name="twitter:card" content="summary_large_image"/);
});

test('baseline detail says it is the archive start, not changes, and is noindex', async () => {
  const base = detail('es', [row(1)], { capture: { id: 1, version: 'v1', detected_at: '2025-01-01T00:00:00+00:00', baseline: true, reimport: false } });
  const { body, head } = await renderer.render(DETAIL, base);
  assert.match(body, /<h1>Inicio del archivo<\/h1>/);
  assert.match(body, /todas las definiciones presentes cuando empezó el archivo \(versión v1\)\. No son cambios/);
  assert.ok(!body.includes('2 vendedores modificados'));
  assert.match(head, /<title>Inicio del archivo \| Universo Destiny<\/title>/);
  assert.match(head, /<meta name="robots" content="noindex"/);
  const en = await renderer.render(DETAIL, { ...base, locale: 'en' });
  assert.match(en.body, /<h1>Archive start<\/h1>/);
  assert.match(en.body, /not changes from a game update/);
});

test('regular update is indexable and shows the vendor summary', async () => {
  const result = await renderer.render(DETAIL, detail('es', [row(1)]));
  assert.ok(!result.head.includes('noindex'));
  assert.match(result.body, /2 vendedores modificados/);
});

test('list page shows real updates, vendor info and the archive-start note instead of the baseline', async () => {
  const list = { schema_version: 1, page: 1, page_size: 20, total: 2, archive_started_at: '2025-01-01T10:00:00+00:00',
    archive_version: 'v1', archive_capture_id: 1, results: [
    { id: 8, version: 'v8', detected_at: '2026-04-01T00:00:00+00:00', counts, vendor_counts: { added: 0, modified: 2, removed: 0, reappeared: 0 } },
    { id: 7, version: 'v7', detected_at: '2026-03-01T00:00:00+00:00', counts: { added: 0, modified: 0, removed: 0, reappeared: 0 }, vendor_counts: { added: 0, modified: 0, removed: 0, reappeared: 0 } }] };
  const ok = (await renderer.render(LIST, { locale: 'es', list, unavailable: false })).body;
  assert.match(ok, /href="\/changes\/8\?lang=es"/);
  assert.match(ok, /href="\/changes\/7\?lang=es"/);
  assert.ok(!ok.includes('href="/changes/1?lang=es"><span'), 'baseline is not listed as an update');
  assert.match(ok, /El archivo empieza el [^<]*\(versión v1\)/);
  assert.match(ok, /href="\/changes\/1\?lang=es">Ver el estado inicial/);
  assert.match(ok, /Añadidos 2/);
  assert.match(ok, /class="zero">Modificados 0/);
  assert.match(ok, /2 vendedores modificados/);
  assert.equal((ok.match(/<a class="search-result"/g) ?? []).length, 2);
  const empty = (await renderer.render(LIST, { locale: 'es', list: { ...list, total: 0, results: [] }, unavailable: false })).body;
  assert.match(empty, /Todavía no hay actualizaciones publicadas/);
  assert.match(empty, /El archivo empieza el/);
  const down = (await renderer.render(LIST, { locale: 'en', list: null, unavailable: true })).body;
  assert.match(down, /change history is unavailable/);
});
