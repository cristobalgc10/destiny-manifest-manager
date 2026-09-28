import test from 'node:test';
import assert from 'node:assert/strict';
import { rawItemUrl } from '../src/lib/item-detail.js';

test('raw Manifest URL preserves hash capture and language', () => {
  assert.equal(rawItemUrl('253843484', 'es', 2), '/api/public/items/253843484/raw/?lang=es&capture=2');
  assert.equal(rawItemUrl('253843484', 'en', 1), '/api/public/items/253843484/raw/?lang=en&capture=1');
  assert.equal(rawItemUrl('253843484', 'es', 2, true), '/api/public/items/253843484/raw/?lang=es&capture=2&download=1');
});
