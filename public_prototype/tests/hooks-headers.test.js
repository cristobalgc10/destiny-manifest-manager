import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { handle, securityHeaders } from '../src/hooks.server.js';

test('handle adds every security header and keeps the locale rewrite', async () => {
  let options;
  const resolve = async (_event, opts) => { options = opts; return new Response('<html lang="es">'); };
  const response = await handle({ event: { url: new URL('http://x/?lang=en') }, resolve });
  assert.equal(response.headers.get('Strict-Transport-Security'), 'max-age=31536000');
  assert.equal(response.headers.get('X-Content-Type-Options'), 'nosniff');
  assert.equal(response.headers.get('Referrer-Policy'), 'strict-origin-when-cross-origin');
  assert.equal(response.headers.get('X-Frame-Options'), 'DENY');
  assert.equal(response.headers.get('Permissions-Policy'), 'camera=(), microphone=(), geolocation=()');
  assert.equal(Object.keys(securityHeaders).length, 5);
  assert.equal(options.transformPageChunk({ html: '<html lang="es">' }), '<html lang="en">');
});

test('kit.csp is auto mode, self-only scripts and no third-party script sources', async () => {
  const { default: config } = await import('../svelte.config.js');
  const { mode, directives } = config.kit.csp;
  assert.equal(mode, 'auto');
  assert.deepEqual(directives['script-src'], ['self']);
  assert.deepEqual(directives['img-src'], ['self', 'https://www.bungie.net', 'data:']);
  assert.ok(!directives['script-src'].includes('unsafe-inline'));
  assert.deepEqual(directives['frame-ancestors'], ['none']);
});
