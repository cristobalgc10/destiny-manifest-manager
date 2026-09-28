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

export function itemSections(item) {
  const sections = ['sources'];
  if (item.stats?.length) sections.push('stats');
  if (item.sockets?.length || item.perks?.length || item.context?.plug_category_hash) sections.push('configuration');
  if (item.description || item.context?.note || item.context?.lore) sections.push('context');
  sections.push('evolution', 'raw');
  return sections;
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
  const text = (sourceCopy[locale] ?? sourceCopy.es)[source.type];
  return Array.isArray(text) ? text[source.current_cycle ? 0 : 1] : text ?? source.type;
}
