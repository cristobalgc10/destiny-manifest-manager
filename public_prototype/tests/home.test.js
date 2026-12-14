import test from 'node:test';
import assert from 'node:assert/strict';
import { nextResets, selectHome, observationCurrent } from '../src/lib/home.js';

const at = (value) => new Date(value);

test('daily and weekly clocks are separate before and at Tuesday reset', () => {
  assert.deepEqual(nextResets(at('2026-09-29T16:59:00Z')), {
    daily: at('2026-09-29T17:00:00Z'), weekly: at('2026-09-29T17:00:00Z')
  });
  assert.deepEqual(nextResets(at('2026-09-29T17:00:00Z')), {
    daily: at('2026-09-30T17:00:00Z'), weekly: at('2026-10-06T17:00:00Z')
  });
});

test('a retained payload becomes old as soon as the reset arrives', () => {
  const home = { reset_day: '2026-09-28', vendors: [], activities: [], sources: [] };
  const row = { current_cycle: true };
  assert.equal(observationCurrent(row, home, at('2026-09-29T16:59:59Z')), true);
  assert.equal(observationCurrent(row, home, at('2026-09-29T17:00:00Z')), false);
});

test('weekend Xur cannot stay featured as current across a retained reset', () => {
  const xur = { hash: '2190858386', enabled: true, current_cycle: true,
    sales: [{ item_hash: '1', current_cycle: true }] };
  const banshee = { hash: '307884248', enabled: true, current_cycle: true,
    sales: [{ item_hash: '2', current_cycle: true }] };
  const data = { reset_day: '2026-09-24', vendors: [xur, banshee], activities: [], sources: [] };
  assert.equal(selectHome(data, at('2026-09-25T17:00:00Z')).featuredVendor.hash, '307884248');
});

test('Friday boundary opens the weekend window only at 17 UTC', () => {
  const xur = { hash: '2190858386', enabled: true, current_cycle: true,
    sales: [{ item_hash: '1', current_cycle: true }] };
  const banshee = { hash: '307884248', enabled: true, current_cycle: true,
    sales: [{ item_hash: '2', current_cycle: true }] };
  const data = { vendors: [xur, banshee], activities: [], sources: [] };
  assert.equal(selectHome(data, at('2026-09-25T16:59:00Z')).featuredVendor.hash, '307884248');
  assert.equal(selectHome(data, at('2026-09-25T17:00:00Z')).featuredVendor.hash, '2190858386');
});

test('another Xur instance and empty or old weekend stock never take priority', () => {
  const anotherXur = { hash: '3442679730', enabled: true, current_cycle: true, sales: [{ current_cycle: true }] };
  const weekendXur = { hash: '2190858386', enabled: true, current_cycle: true, sales: [{ current_cycle: false }] };
  const banshee = { hash: '307884248', enabled: true, current_cycle: true, sales: [{ current_cycle: true }] };
  const result = selectHome({ vendors: [anotherXur, weekendXur, banshee], activities: [], sources: [] },
    at('2026-09-25T18:00:00Z'));
  assert.equal(result.featuredVendor.hash, '307884248');
});

test('weekly milestone cards sort by end date and stable hash', () => {
  const activities = [
    { hash: '8', source: 'milestones', end_date: '2026-09-30T17:00:00Z' },
    { hash: '4', source: 'milestones', end_date: '2026-09-29T17:00:00Z' },
    { hash: '2', source: 'milestones', end_date: '2026-09-29T17:00:00Z' },
    { hash: '1', source: 'profile', end_date: null }
  ];
  const result = selectHome({ activities, vendors: [], sources: [] }, at('2026-09-25T18:00:00Z'));
  assert.deepEqual(result.featuredActivities.map((row) => row.hash), ['2', '4', '8']);
  assert.deepEqual(result.moreActivities.map((row) => row.hash), ['1']);
});

test('vendors reported unavailable are never featured on the home page', () => {
  const banshee = { hash: '307884248', enabled: true, current_cycle: true, availability: { status: 'unavailable' },
    sales: [{ item_hash: '2', current_cycle: true }] };
  const other = { hash: '5', enabled: true, current_cycle: true, availability: { status: 'available' },
    sales: [{ item_hash: '3', current_cycle: true }] };
  const data = { vendors: [banshee, other], activities: [], sources: [] };
  assert.equal(selectHome(data, at('2026-09-29T18:00:00Z')).featuredVendor.hash, '5');
  assert.equal(selectHome({ ...data, vendors: [banshee] }, at('2026-09-29T18:00:00Z')).featuredVendor, null);
});
