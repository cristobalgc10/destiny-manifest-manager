import { error } from '@sveltejs/kit';
import { getItem } from '$lib/items.js';

export function load({ params, data }) {
  const item = getItem(params.hash);
  if (!item && !data.item) error(404, 'Item not found');
  return item ? { item, generic: false } : data;
}
