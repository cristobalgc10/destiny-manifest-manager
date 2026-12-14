import { readPublicResult } from './public-api.js';

const fields = ['kind', 'q', 'subtype', 'tier', 'damage', 'class', 'slot', 'sort', 'page'];

export function normalizeCatalogFilters(params) {
  const get = (key) => String(params?.get ? (params.get(key) ?? '') : (params?.[key] ?? ''));
  const result = Object.fromEntries(fields.map((key) => [key, get(key)]));
  result.kind = result.kind === 'armor' ? 'armor' : 'weapons';
  result.q = result.q.trim().slice(0, 120);
  result.page = /^\d{1,4}$/.test(result.page) && Number(result.page) >= 1 && Number(result.page) <= 1000
    ? String(Number(result.page))
    : '1';
  result.sort = ['name', 'name_desc', 'rarity'].includes(result.sort) ? result.sort : 'name';
  return result;
}

export function catalogHref(filters, locale, changes = {}) {
  const next = { ...normalizeCatalogFilters(filters), ...changes };
  if (Object.keys(changes).some((key) => key !== 'page')) next.page = '1';
  if (changes.kind && changes.kind !== filters.kind) {
    for (const key of ['subtype', 'slot', 'class', 'damage']) next[key] = '';
  }
  const params = new URLSearchParams({ lang: locale, kind: next.kind });
  for (const key of fields.filter((key) => key !== 'kind')) {
    if (next[key] && !(key === 'page' && next[key] === '1') && !(key === 'sort' && next[key] === 'name')) {
      params.set(key, next[key]);
    }
  }
  return `/items?${params}`;
}

export function catalogItemHref(hash, filters, locale) {
  return `/items/${hash}?${new URLSearchParams({ lang: locale, catalog: catalogHref(filters, locale) })}`;
}

export function catalogBackHref(raw, locale) {
  if (typeof raw === 'string' && raw.startsWith('/items?') && raw.length < 1000) {
    const url = new URL(raw, 'https://catalog.invalid');
    if (url.origin === 'https://catalog.invalid' && url.pathname === '/items') {
      return catalogHref(normalizeCatalogFilters(url.searchParams), locale);
    }
  }
  return catalogHref({ kind: 'weapons' }, locale);
}

export async function loadCatalog(fetcher, apiUrl, locale, filters) {
  const params = Object.fromEntries(Object.entries(normalizeCatalogFilters(filters)).filter(([, value]) => value));
  const response = await readPublicResult(fetcher, apiUrl, 'items/', locale, params);
  const data = response.data;
  const valid = data?.schema_version === 1 &&
    (data.capture_id === null || Number.isSafeInteger(data.capture_id)) &&
    Number.isSafeInteger(data.total) && data.total >= 0 &&
    data.page_size === 24 &&
    Number.isInteger(data.page) && data.page >= 1 && data.page <= 1000 &&
    Array.isArray(data.results) && data.results.length <= 24 &&
    data.results.every((row) => row && /^\d{1,10}$/.test(row.hash) && Number(row.hash) <= 4294967295 &&
      typeof row.name === 'string' && ['weapons', 'armor'].includes(row.kind));
  return { catalog: valid ? data : null, unavailable: !valid, invalid: response.status === 400 };
}

const weaponTypes = [
  [6, 'Fusil automático', 'Auto rifle'],
  [7, 'Escopeta', 'Shotgun'],
  [8, 'Ametralladora', 'Machine gun'],
  [9, 'Cañón de mano', 'Hand cannon'],
  [10, 'Lanzacohetes', 'Rocket launcher'],
  [11, 'Fusil de fusión', 'Fusion rifle'],
  [12, 'Fusil de francotirador', 'Sniper rifle'],
  [13, 'Fusil de pulsos', 'Pulse rifle'],
  [14, 'Fusil de explorador', 'Scout rifle'],
  [17, 'Pistola', 'Sidearm'],
  [18, 'Espada', 'Sword'],
  [22, 'Fusil de fusión lineal', 'Linear fusion rifle'],
  [23, 'Lanzagranadas', 'Grenade launcher'],
  [24, 'Subfusil', 'Submachine gun'],
  [25, 'Fusil de rastreo', 'Trace rifle'],
  [31, 'Arco', 'Bow'],
  [33, 'Guja', 'Glaive']
];
const armorTypes = [
  [26, 'Casco', 'Helmet'],
  [27, 'Brazos', 'Gauntlets'],
  [28, 'Pecho', 'Chest'],
  [29, 'Piernas', 'Legs'],
  [30, 'Objeto de clase', 'Class item']
];
const damages = [
  [1, 'Cinético', 'Kinetic'],
  [2, 'Arco', 'Arc'],
  [3, 'Solar', 'Solar'],
  [4, 'Vacío', 'Void'],
  [6, 'Estasis', 'Stasis'],
  [7, 'Atadura', 'Strand']
];
const classes = [
  [0, 'Titán', 'Titan'],
  [1, 'Cazador', 'Hunter'],
  [2, 'Hechicero', 'Warlock'],
  [3, 'Todas las clases', 'All classes']
];
const tiers = [
  [6, 'Excepcional', 'Exotic'],
  [5, 'Leyenda', 'Legendary'],
  [4, 'Peculiar', 'Rare'],
  [3, 'Poco común', 'Uncommon'],
  [2, 'Común', 'Common']
];
const weaponSlots = [
  ['1498876634', 'Cinética', 'Kinetic'],
  ['2465295065', 'Energética', 'Energy'],
  ['953998645', 'Potente', 'Power']
];
const armorSlots = [
  ['3448274439', 'Cabeza', 'Head'],
  ['3551918588', 'Brazos', 'Arms'],
  ['14239492', 'Pecho', 'Chest'],
  ['20886954', 'Piernas', 'Legs'],
  ['1585787867', 'Objeto de clase', 'Class item']
];

export function catalogOptions(locale, kind) {
  const options = (rows) => rows.map(([value, es, en]) => ({ value: String(value), label: locale === 'en' ? en : es }));
  return {
    subtype: options(kind === 'armor' ? armorTypes : weaponTypes),
    tier: options(tiers),
    damage: options(damages),
    class: options(classes),
    slot: options(kind === 'armor' ? armorSlots : weaponSlots),
    sort: options([
      ['name', 'Nombre: A–Z', 'Name: A–Z'],
      ['name_desc', 'Nombre: Z–A', 'Name: Z–A'],
      ['rarity', 'Rareza', 'Rarity']
    ])
  };
}

export function catalogAttribute(options, field, value) {
  return options[field]?.find((option) => option.value === String(value))?.label ?? '';
}
