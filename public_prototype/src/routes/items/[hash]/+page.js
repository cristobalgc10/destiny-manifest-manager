import { error } from '@sveltejs/kit';
import { getItem } from '$lib/items.js';

export function load({ params }) {
  const item = getItem(params.hash);
  if (!item) error(404, 'Item not in this prototype');
  return { item };
}
