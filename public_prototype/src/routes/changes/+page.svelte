<script>
  import Seo from '$lib/Seo.svelte';
  import { CHANGE_KINDS, changeLabels, vendorSummary } from '$lib/changes.js';
  import { formatDetailDate } from '$lib/home-format.js';
  import '../search/search.css';
  import './changes.css';
  export let data;
  $: locale = data.locale;
  $: es = locale === 'es';
  $: labels = changeLabels(locale);
  $: list = data.list;
  $: pageCount = list ? Math.max(1, Math.ceil(list.total / list.page_size)) : 1;
  $: pageHref = (page) => `/changes?lang=${locale}${page > 1 ? `&page=${page}` : ''}`;
</script>

<Seo {locale} path="/changes" feed={{ path: '/feeds/changes.xml', title: es ? 'Universo Destiny · Actualizaciones del Manifest' : 'Universo Destiny · Manifest updates' }} query={{ page: list && list.page > 1 ? list.page : '' }} title={es ? 'Qué ha cambiado en cada actualización' : 'What changed in each update'}
  description={es ? 'Historial de actualizaciones del Manifest de Destiny 2: objetos añadidos, modificados, eliminados y reaparecidos en cada captura.' : 'Destiny 2 Manifest update history: items added, modified, removed and reappeared in every capture.'} />
<main class="public-search-page changes-page">
  <p class="page-eyebrow">MANIFEST / DESTINY 2</p>
  <h1>{es ? 'Cambios' : 'Changes'}</h1>
  <p>{es ? 'Qué ha cambiado en cada actualización del Manifest: objetos añadidos, modificados, eliminados y reaparecidos.' : 'What changed in each Manifest update: items added, modified, removed and reappeared.'}</p>
  {#if !list}
    <p class="changes-note">{es ? 'El historial de cambios no está disponible ahora.' : 'The change history is unavailable right now.'}</p>
  {:else}
    {#if list.archive_started_at}<p class="changes-note changes-archive">{es ? 'El archivo empieza el' : 'The archive starts on'} {formatDetailDate(list.archive_started_at, locale)} ({es ? 'versión' : 'version'} {list.archive_version}). <a href={`/changes/${list.archive_capture_id}?lang=${locale}`}>{es ? 'Ver el estado inicial' : 'View the initial state'}</a></p>{/if}
  {#if !list.results.length}
    <p class="changes-note">{es ? 'Todavía no hay actualizaciones publicadas.' : 'There are no published updates yet.'}</p>
  {:else}
    <div class="search-results-head"><h2>{es ? 'Actualizaciones' : 'Updates'}</h2><span>{list.total}</span></div>
    {#each list.results as capture (capture.id)}
      <a class="search-result" href={`/changes/${capture.id}?lang=${locale}`}>
        <span class="search-result-icon">✦</span>
        <span><small>{formatDetailDate(capture.detected_at, locale)}</small><strong>{es ? 'Actualización' : 'Update'} {capture.version}</strong>
          <span class="changes-counts">{#each CHANGE_KINDS as kind}<span class:zero={!capture.counts[kind]}>{labels[kind]} {capture.counts[kind].toLocaleString(es ? 'es-ES' : 'en-GB')}</span>{/each}</span>
          {#if vendorSummary(capture.vendor_counts, locale)}<em class="changes-vendors">{vendorSummary(capture.vendor_counts, locale)}</em>{/if}</span>
        <b aria-hidden="true">↗</b>
      </a>
    {/each}
    <nav class="changes-pagination" aria-label={es ? 'Páginas de actualizaciones' : 'Update pages'}>
      {#if list.page > 1}<a href={pageHref(list.page - 1)} rel="prev">← {es ? 'Anterior' : 'Previous'}</a>{:else}<span></span>{/if}
      <span>{es ? 'Página' : 'Page'} <strong>{list.page}</strong> {es ? 'de' : 'of'} {pageCount}</span>
      {#if list.page < pageCount}<a href={pageHref(list.page + 1)} rel="next">{es ? 'Siguiente' : 'Next'} →</a>{:else}<span></span>{/if}
    </nav>
  {/if}
  {/if}
</main>
