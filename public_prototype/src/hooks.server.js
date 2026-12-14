export const securityHeaders = {
  'Strict-Transport-Security': 'max-age=31536000',
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'X-Frame-Options': 'DENY',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()'
};

export async function handle({ event, resolve }) {
  const locale = event.url.searchParams.get('lang') === 'en' ? 'en' : 'es';
  const response = await resolve(event, {
    transformPageChunk: ({ html }) => html.replace('<html lang="es">', `<html lang="${locale}">`)
  });
  for (const [name, value] of Object.entries(securityHeaders)) response.headers.set(name, value);
  return response;
}
