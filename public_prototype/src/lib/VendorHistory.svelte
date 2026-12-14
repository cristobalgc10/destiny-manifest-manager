<script>
  import { vendorHref, vendorSourceSummary, vendorAvailabilityLabel } from './vendor-detail.js';
  import VendorGlyph from './VendorGlyph.svelte';
  export let history = null;
  export let hash;
  export let locale = 'es';
  export let selectedDay = null;
  export let page = 1;
  export let unavailable = false;
  $: es = locale === 'es';
  $: pages = Math.ceil((history?.total || 0) / 20);
</script>

{#if unavailable}
  <p class="vendor-empty">{es ? 'No se pudo cargar el historial.' : 'History could not be loaded.'} <a href={vendorHref(hash, {locale, day: selectedDay, tab: 'history', page})}>{es ? 'Reintentar' : 'Retry'}</a></p>
{:else if !history?.results?.length}
  <p class="vendor-empty">{es ? 'No hay capturas en esta página.' : 'No captures on this page.'}</p>
{:else}
  <div class="vendor-history-list">
    {#each history.results as entry (entry.reset_day)}
      <a class:selected={entry.reset_day === selectedDay} href={vendorHref(hash, {locale, day: entry.reset_day})}>
        <span class="vendor-recent-meta"><strong class="vendor-date-icon"><VendorGlyph kind="history" />{entry.reset_day}</strong>{#if entry.location}<span class="vendor-recent-place"><VendorGlyph kind="pin" />{entry.location}</span>{/if}</span><span>{entry.sale_count} {es ? 'ofertas observadas' : 'observed offers'}{entry.location ? '' : ` · ${es ? 'Ubicación no registrada' : 'Location not recorded'}`}</span>
        <small>{vendorAvailabilityLabel(entry, locale, Date.now(), true)} · {vendorSourceSummary(entry.sources, locale)}{entry.coverage?.some(source => !source.published) ? ` · ${es ? 'Cobertura parcial' : 'Partial coverage'}` : ''}</small>
      </a>
    {/each}
  </div>
  {#if pages > 1}
    <nav class="vendor-pages" aria-label={es ? 'Páginas del historial' : 'History pages'}>
      {#if page > 1}<a href={vendorHref(hash, {locale, day: selectedDay, tab: 'history', page: page - 1})}>{es ? 'Anterior' : 'Previous'}</a>{/if}
      <span>{page} / {pages}</span>
      {#if page < pages}<a href={vendorHref(hash, {locale, day: selectedDay, tab: 'history', page: page + 1})}>{es ? 'Siguiente' : 'Next'}</a>{/if}
    </nav>
  {/if}
{/if}
