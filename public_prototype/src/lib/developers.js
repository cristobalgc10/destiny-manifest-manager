import { readPublicResult } from './public-api.js';
import { siteOrigin } from './seo.js';

export const REPOSITORY = 'https://github.com/cristobalgc10/destiny-manifest-manager';
const MAX_ENDPOINTS = 60;

export function apiBase(origin) {
  return `${siteOrigin(origin)}/api/public/`;
}

function resolveRef(spec, node) {
  if (!node?.$ref?.startsWith('#/')) return node;
  return node.$ref.slice(2).split('/').reduce((value, part) => value?.[part], spec);
}

const text = (value) => (typeof value === 'string' ? value.slice(0, 300) : '');

/** Flattens the OpenAPI document into rows the page can render. Returns null for an unusable document. */
export function endpointRows(spec) {
  if (!spec || typeof spec.openapi !== 'string' || !spec.paths || typeof spec.paths !== 'object') return null;
  const rows = [];
  for (const [path, item] of Object.entries(spec.paths)) {
    const operation = item?.get;
    if (!operation || !path.startsWith('/api/public/')) continue;
    const parameters = (operation.parameters ?? []).map((entry) => resolveRef(spec, entry)).filter((entry) => entry?.name && entry.name !== 'lang')
      .map((entry) => ({ name: text(entry.name), in: entry.in === 'path' ? 'path' : 'query', required: entry.required === true }));
    rows.push({ path: text(path), summary: text(operation.summary), tag: text(operation.tags?.[0]), parameters,
      statuses: Object.keys(operation.responses ?? {}).filter((code) => /^\d{3}$/.test(code)) });
  }
  return rows.length ? rows.slice(0, MAX_ENDPOINTS) : null;
}

export async function loadDeveloperPage(fetcher, apiUrl, locale) {
  const { data } = await readPublicResult(fetcher, apiUrl, 'openapi.json', locale);
  const endpoints = endpointRows(data);
  return { endpoints, specVersion: endpoints ? text(data.info?.version) : '' };
}
