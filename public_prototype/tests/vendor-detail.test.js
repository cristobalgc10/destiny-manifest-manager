import test from 'node:test';
import assert from 'node:assert/strict';
import { vendorHref, vendorTimeState, groupVendorSales, vendorSourceSummary } from '../src/lib/vendor-detail.js';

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

test('class-specific exotic class items use their item class even when itemType is zero', () => {
  const category = {key: '2:0', name: 'Ofertas extrañas', order: 0};
  const sales = [
    {item_hash: 'stoicism', item_type_id: 0, item_class_type: 0, category},
    {item_hash: 'relativism', item_type_id: 0, item_class_type: 1, category},
    {item_hash: 'solipsism', item_type_id: 0, item_class_type: 2, category},
    {item_hash: 'unrestricted', item_type_id: 0, item_class_type: null, category}
  ];
  const groups = groupVendorSales(sales, 'es')[0].groups;
  assert.deepEqual(groups.map(group => group.name), ['Titán', 'Cazador', 'Hechicero', 'Clase sin registrar']);
  assert.deepEqual(groups.map(group => group.sales[0].item_hash),
    ['stoicism', 'relativism', 'solipsism', 'unrestricted']);
});

test('universal materials omit redundant class heading unless mixed with restricted offers', () => {
  const category = {key: '2:4', name: 'Recompensas de nivel', order: 4};
  const universal = {item_hash: 'engram', item_type_id: 0, item_class_type: 3, category};
  assert.equal(groupVendorSales([universal], 'es')[0].groups[0].name, '');
  const mixed = groupVendorSales([universal, {...universal, item_hash: 'titan', item_class_type: 0}], 'es')[0];
  assert.deepEqual(mixed.groups.map(group => group.name), ['Titán', 'Todas las clases']);
});

test('history sources use readable labels for only observed classes', () => {
  assert.equal(vendorSourceSummary(['vendors/public', 'character_vendors/class_0', 'character_vendors/class_2'], 'es'),
    'Fuente pública · Cuenta vinculada: Titán y Hechicero');
  assert.equal(vendorSourceSummary(['character_vendors/class_1'], 'en'), 'Linked account: Hunter');
});

import { vendorAvailabilityLabel } from '../src/lib/vendor-detail.js';

test('availability label distinguishes unavailable, available and unconfirmed vendors', () => {
  const now = Date.parse('2026-10-06T18:00:00Z');
  const current = (status) => ({ current_cycle: true, observed_at: '2026-10-06T17:30:00Z', availability: status ? { status } : undefined });
  assert.equal(vendorAvailabilityLabel(current('available'), 'es', now), 'Disponible');
  assert.equal(vendorAvailabilityLabel(current('unavailable'), 'en', now), 'Unavailable');
  assert.equal(vendorAvailabilityLabel(current(), 'es', now), 'Disponibilidad sin confirmar');
  assert.equal(vendorAvailabilityLabel(current('weird'), 'en', now), 'Availability unconfirmed');
});

test('stale observations await an update unless viewing a historical capture', () => {
  const now = Date.parse('2026-10-06T18:00:00Z');
  const stale = { current_cycle: false, availability: { status: 'available' } };
  assert.equal(vendorAvailabilityLabel(stale, 'es', now), 'Disponibilidad por actualizar');
  assert.equal(vendorAvailabilityLabel(stale, 'en', now), 'Availability awaiting update');
  assert.equal(vendorAvailabilityLabel(stale, 'en', now, true), 'Available in that capture');
  assert.equal(vendorAvailabilityLabel({ availability: { status: 'unavailable' } }, 'es', now, true), 'No disponible en esa captura');
  assert.equal(vendorAvailabilityLabel({}, 'en', now, true), 'Availability unconfirmed');
});
