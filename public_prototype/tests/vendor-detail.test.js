import test from 'node:test';
import assert from 'node:assert/strict';
import { vendorHref, vendorTimeState, groupVendorSales } from '../src/lib/vendor-detail.js';

test('vendor links preserve day across tabs and language', () => {
  assert.equal(vendorHref('12', { locale: 'en', day: '2026-09-25', tab: 'details' }),
    '/vendors/12?lang=en&day=2026-09-25&tab=details');
  assert.equal(vendorHref('12', { locale: 'es', tab: 'inventory' }), '/vendors/12?lang=es');
});

test('time state derives countdown from absolute clock', () => {
  const vendor = { next_refresh_at: '2026-09-26T18:00:00Z' };
  assert.equal(vendorTimeState(vendor, Date.parse('2026-09-26T17:58:59Z'), false).seconds, 61);
  assert.equal(vendorTimeState(vendor, Date.parse('2026-09-26T18:00:01Z'), false).mode, 'pending');
  assert.equal(vendorTimeState(vendor, 0, true).mode, 'absolute');
  assert.equal(vendorTimeState({ next_refresh_at: 'bad' }, 0, false).mode, 'unknown');
});

test('grouping keeps cost variants and armor class distinct', () => {
  const sale = { item_hash: '44', item_type_id: 2, tier_type: 6, item_class_type: 1, costs: [{quantity: 1}] };
  const groups = groupVendorSales([sale, {...sale, costs: [{quantity: 2}]}], 'es');
  assert.equal(groups[0].groups[0].name, 'Cazador');
  assert.equal(groups[0].groups[0].sales.length, 2);
});

test('unknown class stays unknown and classes have stable order', () => {
  const sale = {item_type_id: 2, tier_type: 6, costs: []};
  const groups = groupVendorSales([{...sale, item_class_type: null}, {...sale, item_class_type: 2},
    {...sale, item_class_type: 0}], 'es');
  assert.deepEqual(groups[0].groups.map(group => group.name), ['Titán', 'Hechicero', 'Clase sin registrar']);
});

test('official visual category wins over item fallback', () => {
  const result = groupVendorSales([{item_hash: '44', item_type_id: 3, tier_type: 6,
    category: {key: '2:8', name: 'Ofertas extrañas', order: 8}, costs: []}], 'es');
  assert.equal(result[0].key, 'official-2:8');
  assert.equal(result[0].name, 'Ofertas extrañas');
});
