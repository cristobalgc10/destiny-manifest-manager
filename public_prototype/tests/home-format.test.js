import test from 'node:test';
import assert from 'node:assert/strict';
import { formatDetailDate } from '../src/lib/home-format.js';

test('observed detail dates render in Madrid time without invalid Intl options', () => {
  const text = formatDetailDate('2026-09-25T17:03:00Z', 'es');
  assert.match(text, /2026/);
  assert.match(text, /19:03/);
  assert.equal(formatDetailDate(null, 'es'), '—');
});
