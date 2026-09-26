import test from 'node:test';
import assert from 'node:assert/strict';
import { loadVendorPage } from '../src/lib/vendor-detail.js';

const base = 'http://127.0.0.1:18097/api/public/home/';

test('service error does not search Manifest', async () => {
  const calls = [];
  const result = await loadVendorPage(async (url) => {
    calls.push(url); return {ok: false, status: 500};
  }, base, '12', new URL('https://site.test/vendors/12'));
  assert.equal(result.status, 503);
  assert.equal(calls.length, 2);
  assert(!calls.some(url => url.includes('/search/')));
});

test('historical day and history page stay in requested URLs', async () => {
  const calls = [];
  const result = await loadVendorPage(async (url) => {
    calls.push(url);
    return {ok: true, status: 200, json: async () => url.includes('/history/')
      ? {results: [{reset_day: '2026-09-25'}], total: 21, page: 1}
      : {hash: '12', sales: []}};
  }, base, '12', new URL('https://site.test/vendors/12?day=2026-09-25&lang=en&tab=history&page=2'));
  assert.equal(result.day, '2026-09-25');
  assert.equal(result.tab, 'history');
  assert.equal(result.historyPage, 2);
  assert.equal(calls.filter(url => url.includes('/history/')).length, 2);
  assert(calls.some(url => url.includes('day=2026-09-25')));
});

test('invalid hash and day stop before fetching', async () => {
  const fetcher = () => { throw Error('unexpected fetch'); };
  assert.equal((await loadVendorPage(fetcher, base, '4294967296', new URL('https://site.test/'))).status, 400);
  assert.equal((await loadVendorPage(fetcher, base, '12', new URL('https://site.test/?day=2026-02-30'))).status, 400);
  assert.equal((await loadVendorPage(fetcher, base, '12', new URL('https://site.test/?page=10001'))).status, 400);
  assert.equal((await loadVendorPage(fetcher, base, '12', new URL('https://site.test/?lang=fr'))).status, 400);
});

test('404 current may use a definition but historical 404 cannot', async () => {
  const calls = [];
  const fetcher = async (url) => {
    calls.push(url);
    if (url.includes('/search/')) return {ok: true, status: 200, json: async () =>
      ({capture_id: 2, results: [{hash: '12', name: 'Vendor'}]})};
    if (url.includes('/history/')) return {ok: true, status: 200, json: async () => ({results: []})};
    return {ok: false, status: 404};
  };
  const current = await loadVendorPage(fetcher, base, '12', new URL('https://site.test/vendors/12'));
  assert.equal(current.vendor.scope, 'definition');
  calls.length = 0;
  const historical = await loadVendorPage(fetcher, base, '12', new URL('https://site.test/vendors/12?day=2026-09-24'));
  assert.equal(historical.status, 404);
  assert(!calls.some(url => url.includes('/search/')));
});

test('timeout reports service unavailable', async () => {
  const result = await loadVendorPage(async () => { throw Error('timeout'); }, base, '12',
    new URL('https://site.test/vendors/12'));
  assert.equal(result.status, 503);
});

test('history outage keeps vendor inventory', async () => {
  const result = await loadVendorPage(async (url) => url.includes('/history/')
    ? {ok: false, status: 500}
    : {ok: true, status: 200, json: async () => ({hash: '12', sales: [{item_hash: '44'}]})},
  base, '12', new URL('https://site.test/vendors/12'));
  assert.equal(result.status, 200);
  assert.equal(result.vendor.sales.length, 1);
  assert.equal(result.historyUnavailable, true);
});
