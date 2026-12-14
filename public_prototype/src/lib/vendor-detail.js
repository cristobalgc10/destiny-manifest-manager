import { observationCurrent } from './home.js';
import { readPublicResult } from './public-api.js';

export function vendorAvailabilityLabel(vendor, locale = 'es', nowMs = Date.now(), historical = false) {
  const es = locale === 'es';
  if (!historical && !observationCurrent(vendor, null, new Date(nowMs))) return es ? 'Disponibilidad por actualizar' : 'Availability awaiting update';
  const status = vendor?.availability?.status;
  if (status === 'unavailable') return historical ? (es ? 'No disponible en esa captura' : 'Unavailable in that capture') : (es ? 'No disponible' : 'Unavailable');
  if (status === 'available') return historical ? (es ? 'Disponible en esa captura' : 'Available in that capture') : (es ? 'Disponible' : 'Available');
  return es ? 'Disponibilidad sin confirmar' : 'Availability unconfirmed';
}

export function vendorHref(hash, { locale = 'es', day = null, tab = 'inventory', page = 1 } = {}) {
  const params = new URLSearchParams({ lang: locale });
  if (day) params.set('day', day);
  if (tab !== 'inventory') params.set('tab', tab);
  if (tab === 'history' && page > 1) params.set('page', String(page));
  return `/vendors/${hash}?${params}`;
}

export function vendorSourceSummary(sources = [], locale = 'es') {
  const es = locale === 'es';
  const labels = [];
  if (sources.includes('vendors/public')) labels.push(es ? 'Fuente pública' : 'Public source');
  const classNames = es ? ['Titán', 'Cazador', 'Hechicero'] : ['Titan', 'Hunter', 'Warlock'];
  const classes = classNames.filter((_, index) => sources.includes(`character_vendors/class_${index}`));
  if (classes.length) labels.push(`${es ? 'Cuenta vinculada' : 'Linked account'}: ${new Intl.ListFormat(locale, {type: 'conjunction'}).format(classes)}`);
  return labels.join(' · ') || (es ? 'Origen no registrado' : 'Source not recorded');
}

export function vendorTimeState(vendor, nowMs, historical) {
  if (historical) return { mode: 'absolute', seconds: null };
  const at = vendor?.next_refresh_at;
  if (at) {
    const end = Date.parse(at);
    if (!Number.isFinite(end)) return { mode: 'unknown', seconds: null };
    if (end > nowMs) return { mode: 'countdown', seconds: Math.ceil((end - nowMs) / 1000) };
    return { mode: 'pending', seconds: null };
  }
  const expired = vendor?.refreshes?.some(entry => Number.isFinite(Date.parse(entry.at)) && Date.parse(entry.at) <= nowMs);
  return { mode: expired ? 'pending' : 'unknown', seconds: null };
}

export function groupVendorSales(sales = [], locale = 'es') {
  const es = locale === 'es';
  const groups = new Map();
  for (const sale of sales) {
    const armor = sale.item_type_id === 2;
    const weapon = sale.item_type_id === 3;
    const exotic = sale.tier_type === 6;
    const key = sale.category?.key != null ? `official-${sale.category.key}`
      : armor ? (exotic ? 'exotic-armor' : 'armor')
      : weapon ? (exotic ? 'exotic-weapons' : 'weapons') : 'other';
    const name = sale.category?.name || ({'exotic-armor': es ? 'Armaduras excepcionales' : 'Exotic armor',
      'armor': es ? 'Armaduras' : 'Armor', 'exotic-weapons': es ? 'Armas excepcionales' : 'Exotic weapons',
      'weapons': es ? 'Armas' : 'Weapons', other: es ? 'Otros objetos' : 'Other items'})[key];
    if (!groups.has(key)) groups.set(key, { key, name, order: sale.category?.order ?? 100, groups: new Map() });
    const category = groups.get(key);
    const classType = sale.item_class_type;
    const classKey = Number.isInteger(classType) && classType >= 0 && classType <= 3 ? String(classType) : 'unknown';
    const classNames = es ? ['Titán', 'Cazador', 'Hechicero'] : ['Titan', 'Hunter', 'Warlock'];
    const className = classType === 3 ? (es ? 'Todas las clases' : 'All classes')
      : Number.isInteger(classType) && classType >= 0 && classType <= 2 ? classNames[classType]
      : (es ? 'Clase sin registrar' : 'Class not recorded');
    if (!category.groups.has(classKey)) category.groups.set(classKey, { classType, name: className, sales: [], armor: false });
    category.groups.get(classKey).armor ||= armor;
    category.groups.get(classKey).sales.push(sale);
  }
  return [...groups.values()].sort((a, b) => a.order - b.order || a.name.localeCompare(b.name))
    .map(({groups: byClass, ...group}) => {
      const classGroups = [...byClass.values()].sort((a, b) =>
        (Number.isInteger(a.classType) ? a.classType : 4) - (Number.isInteger(b.classType) ? b.classType : 4));
      const hasSpecificClass = classGroups.some(entry => Number.isInteger(entry.classType) && entry.classType <= 2);
      return {...group, groups: classGroups.map(({armor, ...entry}) => ({...entry,
        name: !armor && !hasSpecificClass && (entry.classType == null || entry.classType === 3) ? '' : entry.name}))};
    });
}

export async function loadVendorPage(fetcher, homeApiUrl, hash, url) {
  const rawLocale = url.searchParams.get('lang');
  if (rawLocale && !['es', 'en'].includes(rawLocale)) return { status: 400 };
  const locale = rawLocale === 'en' ? 'en' : 'es';
  const day = url.searchParams.get('day') || null;
  if (!/^[0-9]+$/.test(hash) || Number(hash) > 4294967295 ||
      (day && (!/^\d{4}-\d{2}-\d{2}$/.test(day) || Number.isNaN(Date.parse(`${day}T00:00:00Z`)) ||
      new Date(`${day}T00:00:00Z`).toISOString().slice(0, 10) !== day))) return { status: 400 };
  const requestedTab = url.searchParams.get('tab');
  const tab = ['inventory', 'details', 'location', 'history'].includes(requestedTab) ? requestedTab : 'inventory';
  const rawPage = url.searchParams.get('page') || '1';
  if (!/^[0-9]+$/.test(rawPage) || Number(rawPage) < 1 || Number(rawPage) > 10000) return { status: 400 };
  const historyPage = Number(rawPage);
  const detailPath = `vendors/${hash}/`;
  const historyPath = `vendors/${hash}/history/`;
  const [detail, recent] = await Promise.all([
    readPublicResult(fetcher, homeApiUrl, detailPath, locale, day ? { day } : {}),
    readPublicResult(fetcher, homeApiUrl, historyPath, locale, { page: 1 })
  ]);
  if (detail.status === 503) return { status: 503 };
  let vendor = detail.data;
  if (detail.status === 404 && !day) {
    const found = await readPublicResult(fetcher, homeApiUrl, 'search/', locale, {q: hash, kind: 'vendor'});
    if (found.status === 503) return { status: 503 };
    const definition = found.data?.results?.find(row => row.hash === hash);
    if (definition) vendor = {...definition, scope: 'definition', manifest_capture_id: found.data.capture_id, sales: []};
  }
  if (!vendor) return { status: 404 };
  const historyResult = tab === 'history' && historyPage !== 1
    ? await readPublicResult(fetcher, homeApiUrl, historyPath, locale, { page: historyPage }) : recent;
  return { status: 200, vendor, history: historyResult.data, recentHistory: recent.data?.results?.slice(0, 5) || [],
    locale, day, tab, historyPage, historyUnavailable: historyResult.status !== 200 || recent.status !== 200 };
}
