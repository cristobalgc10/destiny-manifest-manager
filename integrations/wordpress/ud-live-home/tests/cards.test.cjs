const assert = require('node:assert/strict');
const { renderCards } = require('../assets/cards.js');

class Element {
  constructor(tag) { this.tagName = tag; this.children = []; this.textContent = ''; this.attributes = {}; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = [...children]; }
  setAttribute(name, value) { this.attributes[name] = value; }
}
const document = { createElement: (tag) => new Element(tag) };
const root = new Element('section');
const response = { state: 'observed', cards: {
  rotation: { kind: 'rotation', title: '<img src=x onerror=alert(1)>', subtitle: 'Actividad observada',
    image: 'https://evil.example/a.png', items: [], observed_at: '2026-09-28T17:01:00Z', status: 'observed' },
  vendor: { kind: 'vendor', title: 'Xûr', subtitle: 'Agente de los Nueve',
    image: 'https://www.bungie.net/img/xur.jpg', items: [{ name: 'Arma', icon: 'https://www.bungie.net/img/arma.png' }],
    observed_at: '2026-09-28T17:01:00Z', status: 'stale', origin: 'account', sale_count: 19 },
  loot: { kind: 'loot', title: 'Botín', subtitle: 'Recompensa visible', image: '', items: [],
    observed_at: '2026-09-28T17:01:00Z', status: 'observed' }
} };
renderCards(root, response, document);
const all = (node) => [node, ...node.children.flatMap(all)];
const nodes = all(root);
assert.equal(nodes.filter((node) => node.tagName === 'article').length, 3);
assert.equal(nodes.filter((node) => node.tagName === 'a').length, 0);
assert(nodes.some((node) => node.textContent === '<img src=x onerror=alert(1)>'));
assert(!nodes.some((node) => node.tagName === 'img' && node.attributes.src === 'https://evil.example/a.png'));
assert(nodes.some((node) => node.textContent.includes('Último dato observado')));
assert(nodes.some((node) => node.textContent.includes('19 ofertas') && node.textContent.includes('Cuenta vinculada')));
response.cards.vendor.origin = 'mixed';
renderCards(root, response, document);
assert(all(root).some((node) => node.textContent.includes('Fuente pública y cuenta vinculada')));
console.log('cards: 7 checks passed');
