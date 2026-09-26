import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('raw item files contain complete localized Manifest definitions from capture 2', () => {
  for (const [hash, names] of [
    [1298672084, ['Paradoja Perfecta', 'Perfect Paradox']],
    [253843484, ['Chaquetero', 'Turncoat']]
  ]) {
    for (const [index, locale] of ['es', 'en'].entries()) {
      const path = new URL(`../static/manifest/items/${hash}/${locale}.json`, import.meta.url);
      const item = JSON.parse(readFileSync(path, 'utf8'));
      assert.equal(item.hash, hash);
      assert.equal(item.displayProperties.name, names[index]);
      assert.ok(item.sockets.socketEntries.length > 2);
      assert.ok(item.stats.statGroupHash);
      assert.equal('body' in item, false);
    }
  }
});
