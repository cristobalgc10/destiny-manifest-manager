import { readPublicResult } from './public-api.js';

export const CHANGE_KINDS = ['added', 'modified', 'removed', 'reappeared'];
export const CHANGES_PAGE_SIZE = 50;

export function normalizeChangesParams(params) {
  const get = (key) => String(params?.get ? (params.get(key) ?? '') : (params?.[key] ?? ''));
  const page = get('page');
  return {
    kind: CHANGE_KINDS.includes(get('kind')) ? get('kind') : '',
    page: /^\d{1,4}$/.test(page) && Number(page) >= 1 && Number(page) <= 1000 ? String(Number(page)) : '1'
  };
}

export function changesHref(locale, capture, changes = {}) {
  const next = { ...normalizeChangesParams(capture?.params ?? {}), ...changes };
  if ('kind' in changes && !('page' in changes)) next.page = '1';
  const params = new URLSearchParams({ lang: locale });
  if (next.kind) params.set('kind', next.kind);
  if (next.page && next.page !== '1') params.set('page', next.page);
  return `/changes/${capture.id}?${params}`;
}

export function changeLabels(locale) {
  return locale === 'es'
    ? { added: 'Añadidos', modified: 'Modificados', removed: 'Eliminados', reappeared: 'Reaparecidos', all: 'Todos' }
    : { added: 'Added', modified: 'Modified', removed: 'Removed', reappeared: 'Reappeared', all: 'All' };
}

export function vendorSummary(counts, locale) {
  const es = locale === 'es';
  const words = es
    ? { added: ['añadido', 'añadidos'], modified: ['modificado', 'modificados'], removed: ['eliminado', 'eliminados'], reappeared: ['reaparecido', 'reaparecidos'] }
    : { added: ['added', 'added'], modified: ['modified', 'modified'], removed: ['removed', 'removed'], reappeared: ['reappeared', 'reappeared'] };
  return CHANGE_KINDS.filter((kind) => counts?.[kind] > 0)
    .map((kind) => `${counts[kind]} ${es ? (counts[kind] === 1 ? 'vendedor' : 'vendedores') : (counts[kind] === 1 ? 'vendor' : 'vendors')} ${words[kind][counts[kind] === 1 ? 0 : 1]}`)
    .join(' · ');
}

const validCounts = (counts) => counts && CHANGE_KINDS.every((kind) => Number.isSafeInteger(counts[kind]) && counts[kind] >= 0);

export async function loadChangesList(fetcher, apiUrl, locale, page = '1') {
  const response = await readPublicResult(fetcher, apiUrl, 'changes/', locale, { page });
  const data = response.data;
  const valid = data?.schema_version === 1 && Number.isSafeInteger(data.total) && Array.isArray(data.results) &&
    Number.isInteger(data.page) && Number.isInteger(data.page_size) && data.page_size > 0 &&
    (data.archive_started_at === null || typeof data.archive_started_at === 'string') &&
    data.results.every((row) => Number.isSafeInteger(row?.id) && typeof row.version === 'string' && validCounts(row.counts) &&
      (row.vendor_counts === undefined || validCounts(row.vendor_counts)));
  return { list: valid ? data : null, unavailable: !valid };
}

export async function loadChangesDetail(fetcher, apiUrl, id, locale, params) {
  if (!/^\d{1,16}$/.test(id)) return { status: 404, detail: null };
  const { kind, page } = normalizeChangesParams(params);
  const response = await readPublicResult(fetcher, apiUrl, `changes/${id}/`, locale, { ...(kind && { kind }), page });
  const data = response.data;
  const valid = data?.schema_version === 1 && Number.isSafeInteger(data.capture?.id) && validCounts(data.counts) && typeof data.capture.baseline === 'boolean' &&
    (data.vendor_counts === undefined || validCounts(data.vendor_counts)) &&
    Number.isSafeInteger(data.total) && Number.isInteger(data.page) && Number.isInteger(data.page_size) && data.page_size > 0 &&
    Array.isArray(data.results) && data.results.length <= CHANGES_PAGE_SIZE &&
    data.results.every((row) => /^\d{1,10}$/.test(row?.hash) && Number(row.hash) <= 4294967295 &&
      CHANGE_KINDS.includes(row.kind) && typeof row.name === 'string');
  if (valid) return { status: 200, detail: data };
  return { status: response.status === 404 ? 404 : response.status === 400 ? 400 : 503, detail: null };
}
