export async function handle({ event, resolve }) {
  const locale = event.url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  return resolve(event, {
    transformPageChunk: ({ html }) => html.replace('<html lang="es">', `<html lang="${locale}">`)
  });
}
