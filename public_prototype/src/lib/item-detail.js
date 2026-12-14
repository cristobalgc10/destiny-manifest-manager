import { readPublicResult } from './public-api.js';

export function rawItemUrl(hash, locale, capture, download = false) {
  return `/api/public/items/${hash}/raw/?lang=${locale}&capture=${capture}${download ? '&download=1' : ''}`;
}

export function sourceHref(source, locale) {
  if (!source.url) return '';
  return `${source.url}${source.url.includes('?') ? '&' : '?'}lang=${locale}`;
}

export async function loadItemPage(fetcher, apiUrl, hash, locale) {
  if (!/^[0-9]{1,10}$/.test(hash) || Number(hash) > 4294967295 || !['es', 'en'].includes(locale)) {
    return { status: 400, item: null, locale };
  }
  const result = await readPublicResult(fetcher, apiUrl, `items/${hash}/`, locale);
  if (result.status !== 200) return { status: result.status, item: null, locale };
  if (result.data?.schema_version !== 2 || String(result.data.hash) !== hash) {
    return { status: 503, item: null, locale };
  }
  return { status: 200, item: result.data, locale };
}

export function itemTabs(item) {
  const tabs = ['summary'];
  if (item.sockets?.length || item.perks?.length || item.context?.plug_category_hash) tabs.push('perks');
  if (item.context?.lore) tabs.push('lore');
  return [...tabs, 'versions', 'sources'];
}

export function itemTabFromHash(hash) {
  const section = hash.replace(/^#/, '');
  if (section === 'sources') return 'sources';
  if (section === 'configuration' || section === 'perks') return 'perks';
  if (section === 'lore' || section === 'context') return 'lore';
  if (section === 'evolution' || section === 'raw' || section === 'versions') return 'versions';
  return 'summary';
}

const countStatHashes = new Set(['3871231066', '4284893193', '3555269338']);

export function summaryStats(item) {
  const stats = (item.stats ?? []).filter((stat) =>
    Number.isFinite(stat.value) && stat.value !== 0 && stat.name && !/^\d+$/.test(stat.name));
  return {
    bars: stats.filter((stat) => stat.display_maximum === 100 && !countStatHashes.has(stat.hash)),
    metrics: stats.filter((stat) => stat.display_maximum !== 100 || countStatHashes.has(stat.hash))
  };
}

export function summaryPerks(item) {
  const sockets = item.sockets ?? [];
  const fixed = sockets.filter((socket) => socket.possible_count === 1).map((socket) => socket.initial).filter(Boolean);
  const entries = fixed.length ? fixed : sockets.map((socket) => socket.initial).filter(Boolean);
  return [...(item.perks ?? []), ...entries]
    .filter((perk) => perk.name && !/^\d+$/.test(perk.name))
    .slice(0, 4);
}

export function summarySources(sources) {
  const rank = (source) => source.type.startsWith('observed_')
    ? (source.type === 'observed_activity_reward' || source.current_cycle ? 0 : 2)
    : ({ collectible_hint: 1, manifest_activity_reward: 3, manifest_vendor_catalog: 4 }[source.type] ?? 5);
  const seen = new Set();
  const selected = [];
  for (const source of [...sources].sort((a, b) => rank(a) - rank(b))) {
    const key = source.vendor_hash ? `vendor:${source.vendor_hash}`
      : source.activity_hash ? `activity:${source.activity_hash}` : `${source.type}:${source.text ?? source.name}`;
    if (seen.has(key)) continue;
    seen.add(key);
    selected.push(source);
    if (selected.length === 2) break;
  }
  return selected;
}

export function relatedComponents(item) {
  const seen = new Set();
  const related = [];
  for (const socket of item.sockets ?? []) {
    for (const option of [...(socket.reusable ?? []), ...(socket.randomized ?? [])]) {
      if (!option.hash || option.hash === socket.initial?.hash || seen.has(option.hash) ||
          !option.icon || !option.name || /^\d+$/.test(option.name)) continue;
      seen.add(option.hash);
      related.push(option);
      if (related.length === 4) return related;
    }
  }
  return related;
}

const sourceCopy = {
  es: {
    observed_vendor: ['Oferta observada ahora', 'Oferta observada anteriormente'],
    manifest_vendor_catalog: 'Figura en el catálogo del Manifest',
    observed_activity_reward: 'Recompensa visible para la clase observada',
    manifest_activity_reward: 'Recompensa posible según el Manifest',
    collectible_hint: 'Pista del Manifest'
  },
  en: {
    observed_vendor: ['Offer observed now', 'Offer observed previously'],
    manifest_vendor_catalog: 'Listed in the Manifest vendor catalog',
    observed_activity_reward: 'Reward visible for the observed class',
    manifest_activity_reward: 'Possible reward in the Manifest',
    collectible_hint: 'Manifest hint'
  }
};

export function sourcePresentation(source, locale) {
  if (source.type === 'observed_vendor' && source.availability?.status === 'unavailable') {
    return locale === 'en'
      ? (source.current_cycle ? 'Unavailable from this vendor' : 'Unavailable from this vendor in that capture')
      : (source.current_cycle ? 'No disponible en este vendedor' : 'No disponible en este vendedor en esa captura');
  }
  const text = (sourceCopy[locale] ?? sourceCopy.es)[source.type];
  return Array.isArray(text) ? text[source.current_cycle ? 0 : 1] : text ?? source.type;
}
