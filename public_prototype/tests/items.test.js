import test from 'node:test';
import assert from 'node:assert/strict';
import { getItem } from '../src/lib/items.js';

test('weapon page uses the recorded Manifest item and its related definitions', () => {
  const item = getItem('253843484');
  assert.equal(item.capture, 2);
  assert.equal(item.localized.es.name, 'Chaquetero');
  assert.equal(item.localized.en.name, 'Turncoat');
  assert.equal(item.perks.find((perk) => perk.hash === 651256110).name.es, 'Subida de Poder');
  assert.equal(item.stats.find((stat) => stat.hash === 4284893193).value, 140);
  assert.equal(item.catalyst.hash, 4170056386);
  assert.equal(item.localized.es.source, 'Pase de recompensas');
  assert.equal(getItem('999999999'), null);
  assert.equal('currentAvailability' in item, false);
});

test('Perfect Paradox history distinguishes captures from Bungie versions', () => {
  const item = getItem('1298672084');
  assert.equal(item.manifestHistory.version, '244213.26.06.29.2000-1-bnet.65864');
  assert.deepEqual(item.manifestHistory.captures, [1, 2]);
  assert.equal(item.manifestHistory.change, 'unchanged');
});
