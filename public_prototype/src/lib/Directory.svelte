<script>
  import Seo from '$lib/Seo.svelte';
  import '../routes/search/search.css';
  import { vendorAvailabilityLabel } from './vendor-detail.js';
  export let data;
  export let kind;
  $: locale = data.locale;
  $: isVendor = kind === 'vendors';
  $: title = isVendor ? (locale === 'es' ? 'Vendedores' : 'Vendors') : (locale === 'es' ? 'Actividades' : 'Activities');
  $: rows = data.directory?.results ?? [];
</script>

<Seo {locale} path={isVendor ? '/vendors' : '/activities'} {title}
  description={isVendor ? (locale === 'es' ? 'Inventarios de vendedores de Destiny 2 capturados con hora, origen y variantes por clase.' : 'Destiny 2 vendor inventories captured with time, source and class variants.') : (locale === 'es' ? 'Hitos y actividades de Destiny 2 publicados en la última captura, cada uno con su fecha.' : 'Destiny 2 milestones and activities from the latest capture, each with an observation date.')} />
<main class="public-search-page">
  <p class="page-eyebrow">DESTINY 2 / {locale === 'es' ? 'DATOS OBSERVADOS' : 'OBSERVED DATA'}</p>
  <h1>{title}</h1>
  <p>{isVendor ? (locale === 'es' ? 'Inventarios capturados con hora, origen y variantes por clase.' : 'Captured inventories with time, source and class variants.') : (locale === 'es' ? 'Hitos publicados en la última captura. Cada ficha muestra su fecha.' : 'Published milestones from the latest capture, each with an observation date.')}</p>
  <form class="public-search-form" action="/search" method="GET" role="search">
    <input type="hidden" name="lang" value={locale} /><input type="hidden" name="kind" value={isVendor ? 'vendor' : 'activity'} />
    <label for="directory-search">{locale === 'es' ? 'Buscar en el Manifest' : 'Search the Manifest'}</label>
    <div><input id="directory-search" name="q" type="search" minlength="2" placeholder={locale === 'es' ? 'Nombre o hash' : 'Name or hash'} /><button type="submit">{locale === 'es' ? 'Buscar' : 'Search'} ↗</button></div>
  </form>
  <div class="search-results-head"><h2>{locale === 'es' ? 'En la captura' : 'In the capture'}</h2><span>{data.directory?.total ?? 0} · {title}</span></div>
  {#each rows as row (row.hash)}
    <a class="search-result" href={`/${kind}/${row.hash}?lang=${locale}`}>
      <span class="search-result-icon">{#if row.icon}<img src={row.icon} alt="" />{:else}✦{/if}</span>
      <span><small>{row.scope === 'public' ? (locale === 'es' ? 'Fuente pública' : 'Public source') : (locale === 'es' ? 'Cuenta vinculada' : 'Linked account')}</small><strong>{row.name}</strong><em>{isVendor ? `${vendorAvailabilityLabel(row, locale)} · ${row.sale_count} ${locale === 'es' ? 'ofertas observadas' : 'observed offers'}` : (row.observed_at ? new Date(row.observed_at).toLocaleString(locale === 'es' ? 'es-ES' : 'en-GB') : '')}</em></span><b aria-hidden="true">↗</b>
    </a>
  {:else}<p class="search-note">{locale === 'es' ? 'Sin captura disponible.' : 'No capture available.'}</p>{/each}
  <nav class="search-kinds" aria-label={locale === 'es' ? 'Páginas' : 'Pages'}>
    {#if data.page > 1}<a href={`/${kind}?page=${data.page - 1}&lang=${locale}`}>← {locale === 'es' ? 'Anterior' : 'Previous'}</a>{/if}
    {#if data.page * 12 < (data.directory?.total ?? 0)}<a href={`/${kind}?page=${data.page + 1}&lang=${locale}`}>{locale === 'es' ? 'Siguiente' : 'Next'} →</a>{/if}
  </nav>
</main>
