import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { normalizeCatalogFilters } from '../src/lib/item-catalog.js';
import { createRenderer } from './support/render-svelte.js';

const PAGE = '/src/routes/items/+page.svelte';
let renderer;
before(async () => { renderer = await createRenderer(); });
after(async () => { await renderer.close(); });

const item = (hash, extra = {}) => ({
  hash: String(hash), name: `Arma ${hash}`, icon: `https://www.bungie.net/common/i${hash}.jpg`,
  image: `https://www.bungie.net/common/s${hash}.jpg`, kind: 'weapons', subtype: 6, type_name: 'Cañón de mano',
  tier: 6, tier_name: 'Exotic', class_type: 3, damage_type: 3, slot: '1498876634', ...extra
});
const catalog = (results, extra = {}) => ({
  schema_version: 1, capture_id: 42, total: results.length, page: 1, page_size: 24, results, ...extra
});
// Same shape +page.server.js returns: { locale, filters, catalog, unavailable, invalid }
const data = (locale, query, catalogValue) => ({
  locale, filters: normalizeCatalogFilters(new URLSearchParams(query)),
  catalog: catalogValue, unavailable: !catalogValue, invalid: false
});
const html = async (...args) => (await renderer.render(PAGE, data(...args))).body;
const count = (text, needle) => text.split(needle).length - 1;
const cards = (text) => (text.match(/<a class="arsenal-card[ "]/g) ?? []).length;

test('renders one card per item with detail links that carry lang and the catalog query', async () => {
  const body = await html('es', 'kind=weapons&tier=6', catalog([item(101), item(202, { tier: 5, name: 'Otra <b>arma</b>' })]));
  assert.equal(cards(body), 2);
  assert.match(body, /href="\/items\/101\?lang=es&amp;catalog=%2Fitems%3Flang%3Des%26kind%3Dweapons%26tier%3D6"/);
  assert.match(body, /href="\/items\/202\?lang=es/);
  assert.match(body, /<h3>Arma 101<\/h3>/);
  assert.match(body, /#101/);
  assert.match(body, /Cañón de mano/);
  assert.match(body, /arsenal-card exotic/);
  assert.equal(count(body, 'arsenal-card exotic'), 1);
  assert.ok(!body.includes('<b>arma</b>'), 'names are escaped');
  assert.ok(body.includes('Otra &lt;b>arma&lt;/b>'));
  assert.match(body, /src="https:\/\/www\.bungie\.net\/common\/s101\.jpg"/);
  assert.match(body, /Excepcional/);
  assert.match(body, /Cinética/);
  assert.match(body, /damage damage-3/);
});

test('shows totals, manifest capture, archive link and Spanish copy', async () => {
  const body = await html('es', '', catalog([item(1)], { total: 1234, page: 2 }));
  assert.match(body, /<h1>El arsenal/);
  assert.match(body, /<strong>1\.?234<\/strong> armas/);
  assert.match(body, /Manifest #42/);
  assert.match(body, /class="arsenal-archive-link" href="\/search\?lang=es"/);
  assert.match(body, /Buscar en todo el archivo/);
  assert.match(body, /Página <strong>2<\/strong> de 52/);
  assert.match(body, /rel="prev"/);
  assert.match(body, /rel="next"[^>]*>Siguiente/);
  assert.match(body, /Saltar a los resultados/);
  assert.match(body, /El Manifest describe el equipamiento/);
});

test('renders English copy and English links', async () => {
  const body = await html('en', '', catalog([item(1)]));
  assert.match(body, /<h1>The arsenal/);
  assert.match(body, /Search the full archive/);
  assert.match(body, /href="\/search\?lang=en"/);
  assert.match(body, /<strong>1<\/strong> weapons/);
  assert.match(body, /href="\/items\/1\?lang=en/);
  assert.match(body, /Weapons/);
  assert.match(body, /Filters and order/);
  assert.match(body, /The Manifest describes equipment/);
  assert.ok(!body.includes('Buscar en todo el archivo'));
});

test('filter form exposes search, selects with options and the chosen values', async () => {
  const body = await html('es', 'kind=weapons&q=Fate&tier=6&damage=3&sort=rarity', catalog([item(1)]));
  assert.match(body, /<form class="arsenal-form" action="\/items" method="GET" role="search">/);
  assert.match(body, /name="lang" value="es"/);
  assert.match(body, /name="kind" value="weapons"/);
  assert.match(body, /id="arsenal-query"[^>]*value="Fate"/);
  for (const key of ['subtype', 'tier', 'damage', 'slot', 'sort']) assert.match(body, new RegExp(`<select id="filter-${key}" name="${key}"`), key);
  assert.ok(!body.includes('id="filter-class"'), 'class filter is armor-only');
  assert.match(body, /<option value="6" selected="">Excepcional/);
  assert.match(body, /<option value="rarity" selected="">Rareza/);
  assert.match(body, /<option value="">Cualquiera<\/option>/);
  assert.match(body, /Tipo de arma/);
  assert.match(body, /Filtros y orden <!--\[0--><span>2<\/span>/);
  assert.match(body, /aria-label="Quitar Rareza: Excepcional"/);
  assert.match(body, /aria-label="Quitar búsqueda: Fate"/);
  assert.match(body, /Limpiar búsqueda y filtros/);
  assert.match(body, /href="\/items\?lang=es&amp;kind=weapons"/);
});

test('armor kind swaps the damage filter for class and the labels', async () => {
  const body = await html('en', 'kind=armor', catalog([item(9, { kind: 'armor', class_type: 1, damage_type: 0, slot: '3448274439', type_name: '' , subtype: 26 })]));
  assert.match(body, /<select id="filter-class"/);
  assert.ok(!body.includes('id="filter-damage"'));
  assert.match(body, /armor pieces/);
  assert.match(body, /Piece/);
  assert.match(body, /Search armor…/);
  assert.match(body, /Hunter/);
  assert.match(body, /Head/);
  assert.ok(!body.includes('damage damage-'));
});

test('no filters means no clear link and no active-filter nav', async () => {
  const body = await html('es', '', catalog([item(1)]));
  assert.ok(!body.includes('arsenal-clear'));
  assert.ok(!body.includes('arsenal-active-filters'));
});

test('empty result set shows the no-matches state without cards or pagination', async () => {
  const body = await html('es', 'kind=armor&q=zzz', catalog([], { total: 0 }));
  assert.match(body, /No hay coincidencias/);
  assert.match(body, /También puedes buscar por hash/);
  assert.match(body, /href="\/items\?lang=es&amp;kind=armor">Ver todo el equipamiento/);
  assert.equal(cards(body), 0);
  assert.ok(!body.includes('arsenal-pagination'));
  const en = await html('en', '', catalog([], { total: 0 }));
  assert.match(en, /No matches/);
  assert.match(en, /View all equipment/);
});

test('unavailable catalog shows the retry state in both languages', async () => {
  const es = await html('es', 'tier=5', null);
  assert.match(es, /El arsenal no está disponible/);
  assert.match(es, /href="\/items\?lang=es&amp;kind=weapons&amp;tier=5">Volver a intentar/);
  assert.equal(cards(es), 0);
  assert.match(es, /<h2>Equipamiento<\/h2>/);
  const en = await html('en', '', null);
  assert.match(en, /The arsenal is unavailable/);
  assert.match(en, /Try again/);
});

test('first and last pages hide the missing pagination link', async () => {
  const first = await html('es', '', catalog([item(1)], { total: 48, page: 1 }));
  assert.ok(!first.includes('rel="prev"'));
  assert.match(first, /rel="next"/);
  const last = await html('es', 'page=2', catalog([item(1)], { total: 48, page: 2 }));
  assert.ok(last.includes('rel="prev"'));
  assert.ok(!last.includes('rel="next"'));
});

test('navigation in flight announces the update instead of totals', async () => {
  const result = await renderer.render(PAGE, data('es', '', catalog([item(1)])), { navigating: { from: null, to: null, type: 'link' } });
  assert.match(result.body, /Actualizando el arsenal…/);
  assert.match(result.body, /aria-busy="true"/);
});

test('head carries localised title and description', async () => {
  const es = await renderer.render(PAGE, data('es', '', catalog([item(1)])));
  assert.match(es.head, /<title>El arsenal: armas y armaduras \| Universo Destiny<\/title>/);
  const en = await renderer.render(PAGE, data('en', '', catalog([item(1)])));
  assert.match(en.head, /<title>The arsenal: weapons and armor \| Universo Destiny<\/title>/);
});
