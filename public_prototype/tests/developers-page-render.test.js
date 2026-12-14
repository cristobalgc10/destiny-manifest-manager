import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createRenderer } from './support/render-svelte.js';
import { endpointRows, loadDeveloperPage } from '../src/lib/developers.js';

let renderer;
before(async () => { renderer = await createRenderer(); });
after(async () => { await renderer.close(); });

const spec = { openapi: '3.1.0', info: { version: '1.2.3' }, components: { parameters: { hash: { name: 'hash', in: 'path', required: true }, lang: { name: 'lang', in: 'query' } } },
  paths: { '/api/public/items/{hash}/': { get: { summary: 'Item <b>x</b>', tags: ['Items'], parameters: [{ $ref: '#/components/parameters/hash' }, { $ref: '#/components/parameters/lang' }, { name: 'q', in: 'query' }], responses: { 200: {}, 404: {} } } },
    '/other': { get: { summary: 'ignored' } } } };

test('endpointRows flattens the OpenAPI document and rejects junk', () => {
  const rows = endpointRows(spec);
  assert.equal(rows.length, 1);
  assert.deepEqual(rows[0].parameters.map((p) => p.name), ['hash', 'q']);
  assert.equal(rows[0].parameters[0].required, true);
  assert.equal(endpointRows(null), null);
  assert.equal(endpointRows({ openapi: '3.1.0', paths: {} }), null);
});

test('loadDeveloperPage reads openapi.json through the public API helper', async () => {
  let called = '';
  const result = await loadDeveloperPage(async (url) => { called = url; return { ok: true, json: async () => spec }; }, 'http://127.0.0.1:8097/api/public/home/', 'es');
  assert.match(called, /\/api\/public\/openapi\.json/);
  assert.equal(result.endpoints.length, 1);
  assert.equal((await loadDeveloperPage(async () => { throw new Error('x'); }, 'http://127.0.0.1:8097/api/public/home/', 'es')).endpoints, null);
});

test('developers page renders Spanish content, escaped endpoints, links and no scripts', async () => {
  const body = (await renderer.render('/src/routes/developers/+page.svelte', { locale: 'es', endpoints: endpointRows(spec), specVersion: '1.2.3' })).body;
  assert.match(body, /<h1>Desarrolladores<\/h1>/);
  assert.match(body, /\/api\/public\/openapi\.json/);
  assert.match(body, /curl -H &quot;User-Agent|curl -H "User-Agent/);
  assert.match(body, /<code>\/api\/public\/items\/\{hash\}\/<\/code>/);
  assert.ok(!body.includes('<b>x</b>'));
  assert.match(body, /hash\*, q/);
  assert.match(body, /href="\/feeds\/changes\.xml"/);
  assert.match(body, /\/api\/public\/exports\//);
  assert.match(body, /Bungie, Inc\./);
  assert.match(body, /github\.com\/cristobalgc10\/destiny-manifest-manager/);
  assert.ok(!/<script/.test(body.replace(/<svelte:head>[\s\S]*?<\/svelte:head>/, '')));
});

test('developers page English and degraded spec', async () => {
  const body = (await renderer.render('/src/routes/developers/+page.svelte', { locale: 'en', endpoints: null, specVersion: '' })).body;
  assert.match(body, /<h1>Developers<\/h1>/);
  assert.match(body, /href="\/feeds\/xur\.xml\?lang=en"/);
  assert.match(body, /endpoint list is unavailable/);
});

test('changes page advertises the Atom feed', async () => {
  const data = { locale: 'en', list: { schema_version: 1, page: 1, page_size: 20, total: 0, archive_started_at: null, results: [] } };
  const body = (await renderer.render('/src/routes/changes/+page.svelte', data)).head;
  assert.match(body, /<link rel="alternate" type="application\/atom\+xml"[^>]*href="\/feeds\/changes\.xml\?lang=en"/);
});
