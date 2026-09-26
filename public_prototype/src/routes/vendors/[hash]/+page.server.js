import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import { loadVendorPage } from '$lib/vendor-detail.js';

export async function load({ url, params, fetch }) {
  const result = await loadVendorPage(fetch, env.HOME_API_URL, params.hash, url);
  if (result.status !== 200) error(result.status, result.status === 404 ? 'Vendor unavailable' : 'Vendor service unavailable');
  return result;
}
