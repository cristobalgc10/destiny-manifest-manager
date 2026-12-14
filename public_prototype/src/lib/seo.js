export const DEFAULT_SITE_ORIGIN = 'https://db.universodestiny.com';
export const DEFAULT_IMAGE = '/brand/universo-destiny-og.png';
export const SITE_NAME = 'Universo Destiny';
const LOCALES = { es: 'es_ES', en: 'en_GB' };

export function siteOrigin(value) {
  try {
    const url = new URL(value || DEFAULT_SITE_ORIGIN);
    if (['http:', 'https:'].includes(url.protocol)) return url.origin;
  } catch { /* fall through */ }
  return DEFAULT_SITE_ORIGIN;
}

/** Absolute URL for a locale. Spanish is the default (no lang parameter); English adds ?lang=en. */
export function localizedUrl(origin, path, locale, query = {}) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) if (value !== '' && value != null) params.set(key, String(value));
  if (locale === 'en') params.set('lang', 'en');
  const search = params.toString();
  return `${siteOrigin(origin)}${path}${search ? `?${search}` : ''}`;
}

export function truncateText(text, max = 200) {
  const clean = String(text ?? '').replace(/\s+/g, ' ').trim();
  return clean.length <= max ? clean : `${clean.slice(0, max - 1).trimEnd()}…`;
}

export function imageUrl(origin, image) {
  if (typeof image === 'string' && image.startsWith('https://www.bungie.net/')) return image;
  return `${siteOrigin(origin)}${DEFAULT_IMAGE}`;
}

export function buildSeo({ origin, path, locale, query = {}, title, description, image = '', type = 'website' }) {
  const lang = locale === 'en' ? 'en' : 'es';
  const fullTitle = title ? `${title} | ${SITE_NAME}` : SITE_NAME;
  return {
    title: fullTitle,
    description: truncateText(description, 200),
    canonical: localizedUrl(origin, path, lang, query),
    alternates: [
      { hreflang: 'es', href: localizedUrl(origin, path, 'es', query) },
      { hreflang: 'en', href: localizedUrl(origin, path, 'en', query) },
      { hreflang: 'x-default', href: localizedUrl(origin, path, 'es', query) }
    ],
    image: imageUrl(origin, image),
    type,
    locale: LOCALES[lang],
    alternateLocale: LOCALES[lang === 'es' ? 'en' : 'es'],
    siteName: SITE_NAME
  };
}
