import test from 'node:test';
import assert from 'node:assert/strict';
import { findHomeEntity, readHome } from '../src/lib/home-data.js';

test('server reader accepts only versioned public data', async () => {
  const calls = [];
  const fetcher = async (url, options) => {
    calls.push(url);
    assert.equal(options.headers['X-Forwarded-Proto'], 'https');
    return { ok: true, json: async () => ({ schema_version: 1, vendors: [], activities: [], sources: [] }) };
  };
  const result = await readHome(fetcher, 'http://127.0.0.1:8000/api/public/home/', 'en');
  assert.equal(calls[0], 'http://127.0.0.1:8000/api/public/home/?lang=en');
  assert.equal(result.unavailable, false);
  assert.equal(result.home.schema_version, 1);
});

test('external API reads do not set a forwarded protocol', async () => {
  const fetcher = async (_url, options) => {
    assert.equal(options.headers, undefined);
    return { ok: true, json: async () => ({ schema_version: 2, vendors: [], activities: [], sources: [] }) };
  };
  assert.equal((await readHome(fetcher, 'https://db.universodestiny.com/api/public/home/', 'es')).unavailable, false);
});

test('server reader never substitutes sample data on API failure', async () => {
  const fail = async () => { throw new Error('offline'); };
  assert.deepEqual(await readHome(fail, 'http://127.0.0.1:8000/api/public/home/', 'es'),
    { unavailable: true, home: null });
  const wrongVersion = async () => ({ ok: true, json: async () => ({ schema_version: 2 }) });
  assert.deepEqual(await readHome(wrongVersion, 'http://127.0.0.1:8000/api/public/home/', 'es'),
    { unavailable: true, home: null });
});

test('detail links resolve only observed activity and vendor hashes', () => {
  const home = {
    activities: [{ hash: '12', name: 'Weekly milestone' }],
    vendors: [{ hash: '55', name: 'Observed vendor' }]
  };
  assert.equal(findHomeEntity(home, 'activities', '12').name, 'Weekly milestone');
  assert.equal(findHomeEntity(home, 'vendors', '55').name, 'Observed vendor');
  assert.equal(findHomeEntity(home, 'vendors', '12'), null);
  assert.equal(findHomeEntity(null, 'activities', '12'), null);
});
