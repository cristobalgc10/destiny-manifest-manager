import test from 'node:test';
import assert from 'node:assert/strict';
import { readHome } from '../src/lib/home-data.js';
import { formatCountdown, selectHome, filterHomeActivities } from '../src/lib/home.js';

test('reader accepts bounded home v2 with real totals', async () => {
  const fetcher = async () => ({ ok: true, json: async () => ({
    schema_version: 2, counts: { activities: 14, vendors: 231 },
    activities: [], vendors: [], sources: []
  }) });
  const result = await readHome(fetcher, 'http://127.0.0.1:8000/api/public/home/', 'es');
  assert.equal(result.home.counts.vendors, 231);
});

test('countdown includes seconds and never goes negative', () => {
  const now = new Date('2026-09-25T16:59:42Z');
  assert.equal(formatCountdown(new Date('2026-09-25T17:00:00Z'), now), '00h 00m 18s');
  assert.equal(formatCountdown(new Date('2026-09-25T16:00:00Z'), now), '00h 00m 00s');
});

test('home selects observed Xur and keeps reward images on activity', () => {
  const now = new Date('2026-09-25T18:00:00Z');
  const activity = { hash: '12', source: 'milestones', image: 'https://www.bungie.net/img/a.jpg',
    end_date: '2026-09-29T17:00:00Z', visible_rewards: [{ item_hash: '44', icon: 'icon' }] };
  const vendor = { hash: '2190858386', enabled: true, location_index: 0, current_cycle: true,
    sales: [{ item_hash: '1', current_cycle: true }] };
  const result = selectHome({ activities: [activity], vendors: [vendor], sources: [], reset_day: '2026-09-25' }, now);
  assert.equal(result.featuredVendor.hash, '2190858386');
  assert.equal(result.editorial.hash, '12');
  assert.equal(result.featuredActivities[0].visible_rewards[0].item_hash, '44');
});

test('PvP filter excludes unclassified activity without inventing its mode', () => {
  const rows = [{ hash: '1', mode: 'pvp' }, { hash: '2' }];
  const now = new Date('2026-09-25T18:00:00Z');
  assert.deepEqual(filterHomeActivities(rows, 'Todo', 'pvp', now).map((row) => row.hash), ['1']);
  assert.deepEqual(filterHomeActivities(rows, 'Todo', 'all', now).map((row) => row.hash), ['1', '2']);
});
