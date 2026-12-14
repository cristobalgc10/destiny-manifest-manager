import test from 'node:test';
import assert from 'node:assert/strict';
import { historyUrl, comparisonUrl, defaultPair } from '../src/lib/item-evolution.js';

test('history and comparison URLs retain hash language and capture ids', () => {
  assert.equal(historyUrl('77', 'en', 2), '/api/public/items/77/history/?lang=en&page=2');
  assert.equal(comparisonUrl('77', 'es', 1, 2), '/api/public/items/77/compare/?lang=es&old=1&new=2');
  assert.equal(comparisonUrl('77', 'es', 1, 2, true), '/api/public/items/77/compare/?lang=es&old=1&new=2&technical=1');
});

test('default pair uses adjacent retained captures and respects one capture', () => {
  assert.deepEqual(defaultPair([{ capture_id: 3 }, { capture_id: 2 }, { capture_id: 1 }]), [2, 3]);
  assert.deepEqual(defaultPair([{ capture_id: 1 }]), [null, null]);
});

import { previewChangeGroups, hasReadableChanges } from '../src/lib/item-evolution.js';

test('preview change groups keep only non-empty added and removed lists in order', () => {
  const comparison = { summary: { preview_items: { removed: [{ hash: '2' }], added: [{ hash: '1' }, { hash: '3' }] } } };
  assert.deepEqual(previewChangeGroups(comparison), [
    { kind: 'added', items: [{ hash: '1' }, { hash: '3' }] },
    { kind: 'removed', items: [{ hash: '2' }] }
  ]);
  assert.deepEqual(previewChangeGroups({ summary: { preview_items: { added: [], removed: 'x' } } }), []);
  assert.deepEqual(previewChangeGroups(null), []);
});

test('readable changes include preview changes but not an empty summary', () => {
  assert.equal(hasReadableChanges({ summary: {} }), false);
  assert.equal(hasReadableChanges(undefined), false);
  assert.equal(hasReadableChanges({ summary: { stats: [] } }), false);
  assert.equal(hasReadableChanges({ summary: { stats: [{ name: 'Impact' }] } }), true);
  assert.equal(hasReadableChanges({ summary: { name: { old: 'a', new: 'b' } } }), true);
  assert.equal(hasReadableChanges({ summary: { preview_items: { added: [{ hash: '1' }] } } }), true);
});
