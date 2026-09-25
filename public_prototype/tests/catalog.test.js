import test from 'node:test';
import assert from 'node:assert/strict';
import { activities, filterActivities, gameImage } from '../src/lib/catalog.js';

test('Spanish search ignores accents and stays in the selected language', () => {
  const matches = filterActivities('es', 'catedral', false);
  assert.equal(matches.length, 1);
  assert.equal(matches[0].name.es, 'Catedral de las cicatrices');
  assert.equal(filterActivities('en', 'catedral', false).length, 0);
});

test('image filter excludes the Bungie placeholder', () => {
  assert.equal(filterActivities('es', '', true).length, 2);
  assert.equal(activities.length, 3);
  assert.equal(gameImage('/img/theme/destiny/bgs/pgcrs/placeholder.jpg'), null);
  assert.equal(gameImage('/img/misc/missing_icon_d2.png'), null);
});
