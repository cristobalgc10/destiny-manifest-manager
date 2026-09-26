import test from 'node:test';
import assert from 'node:assert/strict';
import { previewStats } from '../src/lib/modifiers.js';
import { getItem } from '../src/lib/items.js';

test('preview adds one plug per socket to base investment, then converts magazine display', () => {
  const item = getItem('1298672084');
  const barrel = item.modSlots[0].options.find((option) => option.hash === 1482024992);
  const magazine = item.modSlots[1].options.find((option) => option.hash === 106909392);
  const result = previewStats(item, [barrel, magazine]);

  assert.equal(result[1240592695], 39);
  assert.equal(result[155624089], 48);
  assert.equal(result[4188031367], 74);
  assert.equal(result[3871231066], 8);
  assert.equal(result[943549884], 43);
});

test('preview clamps displayed stats and preserves base with no selected plugs', () => {
  const item = getItem('1298672084');
  const base = previewStats(item, []);
  assert.equal(base[3871231066], 7);
  assert.equal(base[1240592695], 32);
  const result = previewStats(item, [{ stats: { 1240592695: 200, 943549884: -200 } }]);
  assert.equal(result[1240592695], 100);
  assert.equal(result[943549884], 0);
});
