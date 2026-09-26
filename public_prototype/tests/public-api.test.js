import test from 'node:test';
import assert from 'node:assert/strict';
import { readPublic } from '../src/lib/public-api.js';

test('all reads stay on configured public API base', async () => {
  const calls = [];
  const fetcher = async (url, options) => {
    calls.push(url);
    assert.equal(options.headers['X-Forwarded-Proto'], 'https');
    return { ok: true, json: async () => ({ schema_version: 1, results: [] }) };
  };
  const result = await readPublic(fetcher, 'http://127.0.0.1:18097/api/public/home/', 'search/', 'es', { q: 'Espina' });
  assert.equal(calls[0], 'http://127.0.0.1:18097/api/public/search/?lang=es&q=Espina');
  assert.deepEqual(result, { schema_version: 1, results: [] });
});

test('missing API configuration never returns sample data', async () => {
  assert.equal(await readPublic(async () => { throw Error('should not call'); }, '', 'calendar/', 'es'), null);
});
