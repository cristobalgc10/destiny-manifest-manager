export function historyUrl(hash, locale, page = 1) {
  return `/api/public/items/${hash}/history/?lang=${locale}&page=${page}`;
}

export function comparisonUrl(hash, locale, oldCapture, newCapture, technical = false) {
  return `/api/public/items/${hash}/compare/?lang=${locale}&old=${oldCapture}&new=${newCapture}${technical ? '&technical=1' : ''}`;
}

export function defaultPair(events) {
  return events.length >= 2 ? [events[1].capture_id, events[0].capture_id] : [null, null];
}

export function previewChangeGroups(comparison) {
  const preview = comparison?.summary?.preview_items;
  return ['added', 'removed'].flatMap((kind) => (Array.isArray(preview?.[kind]) && preview[kind].length ? [{ kind, items: preview[kind] }] : []));
}

export function hasReadableChanges(comparison) {
  const summary = comparison?.summary ?? {};
  return Boolean(summary.name || summary.description || summary.flavor_text || summary.perks ||
    summary.stats?.length || summary.sockets?.length || summary.related?.length || previewChangeGroups(comparison).length);
}
