<script>
  import { env } from '$env/dynamic/public';
  import { buildSeo } from './seo.js';
  export let locale = 'es';
  export let path = '/';
  export let query = {};
  export let title = '';
  export let description = '';
  export let image = '';
  export let type = 'website';
  export let noindex = false;
  /** Atom feed advertised to readers, e.g. { path: '/feeds/changes.xml', title: '...' }. */
  export let feed = null;
  $: seo = buildSeo({ origin: env.PUBLIC_SITE_ORIGIN, path, locale, query, title, description, image, type });
</script>

<svelte:head>
  <title>{seo.title}</title>
  <meta name="description" content={seo.description} />
  {#if noindex}<meta name="robots" content="noindex" />{/if}
  <link rel="canonical" href={seo.canonical} />
  {#if feed}<link rel="alternate" type="application/atom+xml" title={feed.title} href={`${feed.path}${locale === 'en' ? '?lang=en' : ''}`} />{/if}
  {#each seo.alternates as alternate}<link rel="alternate" hreflang={alternate.hreflang} href={alternate.href} />{/each}
  <meta property="og:site_name" content={seo.siteName} />
  <meta property="og:type" content={seo.type} />
  <meta property="og:title" content={seo.title} />
  <meta property="og:description" content={seo.description} />
  <meta property="og:url" content={seo.canonical} />
  <meta property="og:image" content={seo.image} />
  <meta property="og:locale" content={seo.locale} />
  <meta property="og:locale:alternate" content={seo.alternateLocale} />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content={seo.title} />
  <meta name="twitter:description" content={seo.description} />
  <meta name="twitter:image" content={seo.image} />
</svelte:head>
