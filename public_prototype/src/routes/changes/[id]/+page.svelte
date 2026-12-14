<script>
  import Seo from '$lib/Seo.svelte';
  import { CHANGE_KINDS, changeLabels, changesHref, vendorSummary } from '$lib/changes.js';
  import { formatDetailDate } from '$lib/home-format.js';
  import '../../search/search.css';
  import '../changes.css';
  export let data;
  $: locale = data.locale;
  $: es = locale === 'es';
  $: labels = changeLabels(locale);
  $: detail = data.detail;
  $: capture = detail.capture;
  $: kind = detail.kind;
  $: pageCount = Math.max(1, Math.ceil(detail.total / detail.page_size));
  $: allTotal = CHANGE_KINDS.reduce((sum, key) => sum + detail.counts[key], 0);
  $: href = (changes) => changesHref(locale, { id: capture.id, params: { kind, page: String(detail.page) } }, changes);
  $: baseline = capture.baseline;
  $: heading = baseline ? (es ? 'Inicio del archivo' : 'Archive start') : `${es ? 'Actualización' : 'Update'} ${capture.version}`;
  $: title = `${heading}${kind ? `: ${labels[kind]}` : ''}`;
</script>

<Seo {locale} path={`/changes/${capture.id}`} query={{ kind, page: detail.page > 1 ? detail.page : '' }} {title} noindex={baseline || capture.reimport}
  description={baseline
    ? (es ? `Inicio del archivo de Universo Destiny: definiciones del Manifest de Destiny 2 presentes al empezar a archivar (versión ${capture.version}).` : `Universo Destiny archive start: Destiny 2 Manifest definitions present when archiving began (version ${capture.version}).`)
    : es
    ? `Cambios del Manifest de Destiny 2 en la actualización ${capture.version}: ${detail.counts.added} objetos añadidos, ${detail.counts.modified} modificados, ${detail.counts.removed} eliminados y ${detail.counts.reappeared} reaparecidos.`
    : `Destiny 2 Manifest changes in update ${capture.version}: ${detail.counts.added} items added, ${detail.counts.modified} modified, ${detail.counts.removed} removed and ${detail.counts.reappeared} reappeared.`} />
<main class="public-search-page changes-page">
  <a class="changes-back" href={`/changes?lang=${locale}`}>← {es ? 'Todas las actualizaciones' : 'All updates'}</a>
  <p class="page-eyebrow">MANIFEST #{capture.id} / {formatDetailDate(capture.detected_at, locale)}</p>
  <h1>{heading}</h1>
  {#if baseline}<p class="changes-note">{es ? `Estas son todas las definiciones presentes cuando empezó el archivo (versión ${capture.version}). No son cambios de una actualización del juego.` : `These are all the definitions present when archiving started (version ${capture.version}). They are not changes from a game update.`}</p>
  {:else}<p>{es ? 'Objetos de Destiny 2 que cambiaron en esta captura del Manifest.' : 'Destiny 2 items that changed in this Manifest capture.'}</p>
  {#if vendorSummary(detail.vendor_counts, locale)}<p class="changes-vendors">{vendorSummary(detail.vendor_counts, locale)}</p>{/if}{/if}
  <nav class="search-kinds" aria-label={es ? 'Tipo de cambio' : 'Change kind'}>
    <a class:current={!kind} aria-current={!kind ? 'page' : undefined} href={href({ kind: '' })}>{labels.all} ({allTotal.toLocaleString(es ? 'es-ES' : 'en-GB')})</a>
    {#each CHANGE_KINDS as key}
      <a class:current={kind === key} aria-current={kind === key ? 'page' : undefined} href={href({ kind: key })}>{labels[key]} ({detail.counts[key].toLocaleString(es ? 'es-ES' : 'en-GB')})</a>
    {/each}
  </nav>
  {#if !detail.results.length}
    <p class="changes-note">{es ? 'No hay objetos con este tipo de cambio en esta actualización.' : 'No items with this kind of change in this update.'}</p>
  {:else}
    <div class="search-results-head"><h2>{kind ? labels[kind] : labels.all}</h2><span>{detail.total.toLocaleString(es ? 'es-ES' : 'en-GB')}</span></div>
    {#each detail.results as row (`${row.kind}-${row.hash}`)}
      <a class="search-result" href={`/items/${row.hash}?lang=${locale}`}>
        <span class="search-result-icon">{#if row.icon}<img src={row.icon} alt="" loading="lazy" width="55" height="55" />{:else}✦{/if}</span>
        <span><small>{[row.item_type, row.tier_name].filter(Boolean).join(' · ') || (es ? 'Objeto' : 'Item')}<span class={`changes-badge ${row.kind}`}>{labels[row.kind]}</span></small><strong>{row.name}</strong><em>#{row.hash}</em></span><b aria-hidden="true">↗</b>
      </a>
    {/each}
    <nav class="changes-pagination" aria-label={es ? 'Páginas de cambios' : 'Change pages'}>
      {#if detail.page > 1}<a href={href({ page: String(detail.page - 1) })} rel="prev">← {es ? 'Anterior' : 'Previous'}</a>{:else}<span></span>{/if}
      <span>{es ? 'Página' : 'Page'} <strong>{detail.page}</strong> {es ? 'de' : 'of'} {pageCount}</span>
      {#if detail.page < pageCount}<a href={href({ page: String(detail.page + 1) })} rel="next">{es ? 'Siguiente' : 'Next'} →</a>{:else}<span></span>{/if}
    </nav>
  {/if}
</main>
