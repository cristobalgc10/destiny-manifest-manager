export function load({ url }) {
  return { locale: url.searchParams.get('lang') === 'en' ? 'en' : 'es' };
}
