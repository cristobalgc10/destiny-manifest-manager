import test from 'node:test';
import assert from 'node:assert/strict';
import { buildSeo, localizedUrl, siteOrigin, truncateText } from '../src/lib/seo.js';

test('siteOrigin defaults and rejects non-http values', () => {
  assert.equal(siteOrigin(undefined), 'https://db.universodestiny.com');
  assert.equal(siteOrigin('https://example.org/path/'), 'https://example.org');
  assert.equal(siteOrigin('javascript:alert(1)'), 'https://db.universodestiny.com');
  assert.equal(siteOrigin('not a url'), 'https://db.universodestiny.com');
});

test('localizedUrl: Spanish has no lang parameter, English adds it', () => {
  assert.equal(localizedUrl('', '/items/5', 'es'), 'https://db.universodestiny.com/items/5');
  assert.equal(localizedUrl('', '/items/5', 'en'), 'https://db.universodestiny.com/items/5?lang=en');
  assert.equal(localizedUrl('http://localhost:3000', '/items', 'en', { kind: 'armor', page: '' }), 'http://localhost:3000/items?kind=armor&lang=en');
});

test('buildSeo produces canonical, hreflang alternates, image fallback and locale', () => {
  const en = buildSeo({ path: '/vendors/9', locale: 'en', title: 'Zavala', description: 'x', image: 'https://www.bungie.net/img/z.jpg' });
  assert.equal(en.title, 'Zavala | Universo Destiny');
  assert.equal(en.canonical, 'https://db.universodestiny.com/vendors/9?lang=en');
  assert.deepEqual(en.alternates.map((a) => [a.hreflang, a.href]), [
    ['es', 'https://db.universodestiny.com/vendors/9'], ['en', 'https://db.universodestiny.com/vendors/9?lang=en'],
    ['x-default', 'https://db.universodestiny.com/vendors/9']]);
  assert.equal(en.image, 'https://www.bungie.net/img/z.jpg');
  assert.equal(en.locale, 'en_GB');
  const es = buildSeo({ path: '/', locale: 'es', title: '', description: 'd', image: 'https://evil.example/x.png' });
  assert.equal(es.title, 'Universo Destiny');
  assert.equal(es.image, 'https://db.universodestiny.com/brand/universo-destiny-og.png');
  assert.equal(es.locale, 'es_ES');
});

test('truncateText collapses whitespace and bounds length', () => {
  assert.equal(truncateText('  a \n b  '), 'a b');
  assert.equal(truncateText('x'.repeat(300), 50).length, 50);
});
