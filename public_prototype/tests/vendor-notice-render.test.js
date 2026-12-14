import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createRenderer } from './support/render-svelte.js';

const PAGE = '/src/routes/vendors/[hash]/+page.svelte';
let renderer;
before(async () => { renderer = await createRenderer(); });
after(async () => { await renderer.close(); });

const vendor = (extra = {}) => ({ hash: '12', name: 'Banshee-44', sales: [], coverage: [], refreshes: [], ...extra });
const page = (vendorValue, extra = {}) => ({
  vendor: vendorValue, locale: 'es', day: null, tab: 'inventory', history: null, recentHistory: [],
  historyPage: 1, historyUnavailable: false, ...extra
});
const body = async (data) => (await renderer.render(PAGE, data)).body;

test('unavailable vendor explains that retained offers are not accessible now', async () => {
  const es = await body(page(vendor({ scope: 'public', availability: { status: 'unavailable' } })));
  assert.match(es, /<p class="vendor-notice"><strong>[^<]+\.<\/strong> El inventario conserva ofertas observadas; no indica ofertas accesibles ahora\./);
  const en = await body(page(vendor({ scope: 'public', availability: { status: 'unavailable' } }), { locale: 'en' }));
  assert.match(en, /The inventory retains observed offers; it does not indicate offers accessible now\./);
});

test('definition-only vendors say availability is unverified', async () => {
  const es = await body(page(vendor({ scope: 'definition' })));
  assert.match(es, /Definición del Manifest\. Disponibilidad no comprobada\./);
  assert.ok(!es.includes('El inventario conserva'));
  assert.match(await body(page(vendor({ scope: 'definition' }), { locale: 'en' })), /Manifest definition\. Availability unverified\./);
});

test('unconfirmed current observation shows the generic notice, historical days do not', async () => {
  const unconfirmed = vendor({ scope: 'public', current_cycle: true, freshness: 'stale' });
  assert.match(await body(page(unconfirmed)), /Esta observación no confirma disponibilidad actual para todos los jugadores\./);
  assert.match(await body(page(unconfirmed, { locale: 'en' })), /This observation does not confirm current availability for all players\./);
  const historical = await body(page(unconfirmed, { day: '2026-09-25' }));
  assert.ok(!historical.includes('vendor-notice'));
  assert.match(historical, /Inventario observado el 2026-09-25/);
});

test('confirmed current public observation shows no notice', async () => {
  const confirmed = vendor({ scope: 'public', current_cycle: true, freshness: 'confirmed_current', availability: { status: 'available' } });
  assert.ok(!(await body(page(confirmed))).includes('vendor-notice'));
});

test('details tab shows the availability label', async () => {
  const text = await body(page(vendor({ scope: 'public', availability: { status: 'unavailable' } }), { tab: 'details' }));
  assert.match(text, /<dt>Disponibilidad<\/dt><dd>[^<]+<\/dd>/);
});
