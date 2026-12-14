<script>
  import { rawItemUrl } from './item-detail.js';
  import { historyUrl, comparisonUrl, defaultPair, previewChangeGroups, hasReadableChanges } from './item-evolution.js';

  export let hash;
  export let locale = 'es';
  export let expanded = false;

  let identity = '';
  let attempted = false;
  let loading = false;
  let error = '';
  let history = null;
  let events = [];
  let oldCapture = null;
  let newCapture = null;
  let comparison = null;
  let comparing = false;
  let technical = null;
  let technicalLoading = false;
  let comparisonError = '';

  const copy = {
    es: {
      open: 'Explorar capturas', close: 'Ocultar evolución', loading: 'Cargando capturas…',
      error: 'No se pudo cargar el historial.', retry: 'Reintentar', single: 'Aún no hay dos capturas para comparar.',
      noChange: 'Sin cambios observados entre estas capturas.', observed: 'Captura observada',
      from: 'Anterior', to: 'Nueva', compare: 'Comparar', comparing: 'Comparando…',
      comparisonError: 'No se pudo comparar estas capturas.', direct: 'Cambio en el objeto',
      indirect: 'Cambio en definición relacionada', unchanged: 'Sin cambios registrados',
      removed: 'Objeto retirado', reappeared: 'Objeto reaparecido', added: 'Objeto incorporado',
      modified: 'Objeto modificado', name: 'Nombre', description: 'Descripción', flavor: 'Texto de ambientación', stats: 'Estadísticas base',
      sockets: 'Sockets', perks: 'Ventajas', yes: 'Cambios registrados', missing: 'Sin definición',
      unresolved: 'Referencia sin resolver', technical: 'Ver diferencias JSON',
      technicalLoading: 'Cargando diferencias…', technicalHide: 'Ocultar diferencias JSON',
      raw: 'Ver JSON de esta captura', download: 'Descargar JSON', more: 'Más capturas', version: 'Versión Bungie',
      noPatch: 'Las fechas indican cuándo observamos el Manifest, no cuándo se aplicó un parche.',
      preview: 'Cambios en la vista previa',
      previewAdded: 'objetos añadidos a la vista previa',
      previewAddedOne: 'objeto añadido a la vista previa',
      previewRemoved: 'objetos retirados de la vista previa',
      previewRemovedOne: 'objeto retirado de la vista previa',
      previewMissing: 'Sin definición en esta captura',
      previewContext: 'Cambios en la lista de vista previa del Manifest. No confirman disponibilidad actual ni recompensas garantizadas.',
      otherChanges: 'Hay cambios en otros campos del objeto. Puedes consultarlos en las diferencias JSON.'
    },
    en: {
      open: 'Explore captures', close: 'Hide evolution', loading: 'Loading captures…',
      error: 'Could not load history.', retry: 'Retry', single: 'There are not yet two captures to compare.',
      noChange: 'No changes observed between these captures.', observed: 'Observed capture',
      from: 'Earlier', to: 'Later', compare: 'Compare', comparing: 'Comparing…',
      comparisonError: 'Could not compare these captures.', direct: 'Item definition changed',
      indirect: 'Related definition changed', unchanged: 'No recorded changes',
      removed: 'Item removed', reappeared: 'Item reappeared', added: 'Item added',
      modified: 'Item modified', name: 'Name', description: 'Description', flavor: 'Flavor text', stats: 'Base stats', sockets: 'Sockets',
      perks: 'Perks', yes: 'Changes recorded', missing: 'No definition',
      unresolved: 'Unresolved reference', technical: 'Show JSON differences',
      technicalLoading: 'Loading differences…', technicalHide: 'Hide JSON differences',
      raw: 'View JSON from this capture', download: 'Download JSON', more: 'More captures', version: 'Bungie version',
      noPatch: 'Dates show when we observed the Manifest, not when a game patch was applied.',
      preview: 'Item preview changes',
      previewAdded: 'items added to the preview',
      previewAddedOne: 'item added to the preview',
      previewRemoved: 'items removed from the preview',
      previewRemovedOne: 'item removed from the preview',
      previewMissing: 'No definition in this capture',
      previewContext: 'Changes to the Manifest preview list. They do not confirm current availability or guaranteed rewards.',
      otherChanges: 'Other item fields have changed. View the JSON differences for details.'
    }
  };
  $: t = copy[locale] ?? copy.es;
  $: if (identity !== `${hash}/${locale}`) {
    identity = `${hash}/${locale}`;
    attempted = false;
    history = null;
    events = [];
    comparison = null;
    technical = null;
  }
  $: if (expanded && !attempted && typeof window !== 'undefined') loadHistory(1);

  function date(value) {
    const parsed = new Date(value);
    return Number.isNaN(parsed.valueOf()) ? value : parsed.toLocaleString(locale === 'es' ? 'es-ES' : 'en-US', {
      timeZone: 'Europe/Madrid', dateStyle: 'medium', timeStyle: 'short'
    });
  }

  async function read(url) {
    const response = await fetch(url, { signal: AbortSignal.timeout(8000) });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return response.json();
  }

  async function loadHistory(page) {
    const key = identity;
    attempted = true;
    loading = true;
    error = '';
    try {
      const result = await read(historyUrl(hash, locale, page));
      if (key !== identity) return;
      history = result;
      events = page === 1 ? result.events : [...events, ...result.events];
      if (page === 1) {
        [oldCapture, newCapture] = defaultPair(events);
        if (oldCapture && newCapture) await loadComparison();
      }
    } catch {
      if (key === identity) error = t.error;
    } finally {
      if (key === identity) loading = false;
    }
  }

  async function loadComparison() {
    if (!oldCapture || !newCapture || Number(oldCapture) >= Number(newCapture)) {
      comparisonError = locale === 'es' ? 'Elige una captura anterior y otra posterior.' : 'Choose an earlier and a later capture.';
      return;
    }
    const key = `${identity}/${oldCapture}/${newCapture}`;
    comparing = true;
    comparisonError = '';
    comparison = null;
    technical = null;
    try {
      const result = await read(comparisonUrl(hash, locale, oldCapture, newCapture));
      if (key === `${identity}/${oldCapture}/${newCapture}`) comparison = result;
    } catch {
      if (key === `${identity}/${oldCapture}/${newCapture}`) comparisonError = t.comparisonError;
    } finally {
      if (key === `${identity}/${oldCapture}/${newCapture}`) comparing = false;
    }
  }

  async function loadTechnical() {
    if (technical) { technical = null; return; }
    const key = `${identity}/${oldCapture}/${newCapture}`;
    technicalLoading = true;
    comparisonError = '';
    try {
      const result = await read(comparisonUrl(hash, locale, oldCapture, newCapture, true));
      if (key === `${identity}/${oldCapture}/${newCapture}`) technical = result;
    } catch {
      if (key === `${identity}/${oldCapture}/${newCapture}`) comparisonError = t.comparisonError;
    } finally {
      if (key === `${identity}/${oldCapture}/${newCapture}`) technicalLoading = false;
    }
  }

  function kindLabel(kind) { return t[kind] ?? kind; }
</script>

{#snippet previewItemLabel(item)}
  {#if item.icon}<img src={item.icon} alt="" width="44" height="44" loading="lazy" />{:else}<span class="item-evolution-icon-missing" aria-hidden="true"></span>{/if}
  <span><strong>{item.name}</strong><small>#{item.hash}{item.unresolved ? ` · ${t.previewMissing}` : ''}</small></span>
{/snippet}

<div class="item-evolution">
  <p class="item-note">{t.noPatch}</p>
  <button class="item-evolution-toggle" type="button" aria-expanded={expanded} on:click={() => expanded = !expanded}>
    {expanded ? t.close : t.open} {expanded ? '−' : '↗'}
  </button>
  {#if expanded}
    {#if loading && !history}<p role="status" class="item-note">{t.loading}</p>{/if}
    {#if error}<p role="alert" class="item-note">{error} <button type="button" on:click={() => loadHistory(1)}>{t.retry}</button></p>{/if}
    {#if history}
      <ol class="item-evolution-timeline">
        {#each events as event}
          <li>
            <strong>#{event.capture_id} · {kindLabel(event.kind)}</strong>
            <span>{t.observed}: <time datetime={event.detected_at}>{date(event.detected_at)}</time></span>
            <small>{t.version}: {event.version}</small>
            {#if event.direct && event.related_count}<small>{t.direct} · {t.indirect} ({event.related_count})</small>{/if}
            {#if !event.direct && event.related_count}<small>{t.indirect} ({event.related_count})</small>{/if}
          </li>
        {/each}
      </ol>
      {#if events.length < history.total}<button class="item-evolution-more" type="button" disabled={loading} on:click={() => loadHistory(history.page + 1)}>{t.more}</button>{/if}
      {#if history.total < 2}
        <p class="item-empty">{t.single}</p>
      {:else}
        <div class="item-evolution-controls">
          <label>{t.from}<select bind:value={oldCapture} on:change={loadComparison}>{#each events as event}<option value={event.capture_id}>#{event.capture_id} · {date(event.detected_at)}</option>{/each}</select></label>
          <label>{t.to}<select bind:value={newCapture} on:change={loadComparison}>{#each events as event}<option value={event.capture_id}>#{event.capture_id} · {date(event.detected_at)}</option>{/each}</select></label>
          <button type="button" disabled={comparing} on:click={loadComparison}>{t.compare}</button>
        </div>
        {#if comparing}<p role="status" class="item-note">{t.comparing}</p>{/if}
        {#if comparisonError}<p role="alert" class="item-note">{comparisonError}</p>{/if}
        {#if comparison}
          <div class="item-evolution-result">
            {#if !comparison.old_present || !comparison.new_present}<p>{!comparison.old_present ? `${t.from}: ${t.missing}` : `${t.to}: ${t.missing}`}</p>{/if}
            {#if comparison.direct_count === 0 && comparison.related_count === 0 && !comparison.unresolved_references.length}<p>{t.noChange}</p>{/if}
            {#if comparison.direct_count > 0 && !hasReadableChanges(comparison)}<p>{t.otherChanges}</p>{/if}
            {#if previewChangeGroups(comparison).length}
              <section class="item-evolution-preview">
                <h3>{t.preview}</h3>
                <p>{t.previewContext}</p>
                {#each previewChangeGroups(comparison) as group}
                  <div class="item-evolution-preview-group">
                    <h4><span>{group.items.length}</span> {group.kind === 'added' ? (group.items.length === 1 ? t.previewAddedOne : t.previewAdded) : (group.items.length === 1 ? t.previewRemovedOne : t.previewRemoved)}</h4>
                    <ul>
                      {#each group.items as item}
                        <li>
                          {#if item.unresolved}
                            <div class="item-evolution-preview-entry">{@render previewItemLabel(item)}</div>
                          {:else}
                            <a class="item-evolution-preview-entry" href={`/items/${encodeURIComponent(item.hash)}?lang=${locale}`}>{@render previewItemLabel(item)}</a>
                          {/if}
                        </li>
                      {/each}
                    </ul>
                  </div>
                {/each}
              </section>
            {/if}
            {#if comparison.summary.name}<div class="item-evolution-change"><strong>{t.name}</strong><span>{comparison.summary.name.old ?? '—'}</span><span>{comparison.summary.name.new ?? '—'}</span></div>{/if}
            {#if comparison.summary.description}<div class="item-evolution-change"><strong>{t.description}</strong><span>{comparison.summary.description.old ?? '—'}</span><span>{comparison.summary.description.new ?? '—'}</span></div>{/if}
            {#if comparison.summary.flavor_text}<div class="item-evolution-change"><strong>{t.flavor}</strong><span>{comparison.summary.flavor_text.old ?? '—'}</span><span>{comparison.summary.flavor_text.new ?? '—'}</span></div>{/if}
            {#each comparison.summary.stats as stat}<div class="item-evolution-change"><strong>{stat.name}</strong><span>{stat.old ?? '—'}</span><span>{stat.new ?? '—'}</span></div>{/each}
            {#each comparison.summary.sockets ?? [] as socket}<div class="item-evolution-change"><strong>{t.sockets} #{socket.index + 1}</strong><span>{socket.old_initial ?? t.missing} · {socket.old_possible_count ?? 0}</span><span>{socket.new_initial ?? t.missing} · {socket.new_possible_count ?? 0}</span></div>{/each}
            {#if comparison.summary.perks}<div class="item-evolution-change"><strong>{t.perks}</strong><span>{comparison.summary.perks.old.join(', ') || '—'}</span><span>{comparison.summary.perks.new.join(', ') || '—'}</span></div>{/if}
            {#each comparison.summary.related ?? [] as related}<div class="item-evolution-change"><strong>{t.indirect}<small> {related.type} / {related.key}</small></strong><span>{related.old_name}<small>{related.old_description}</small></span><span>{related.new_name}<small>{related.new_description}</small></span></div>{/each}
            {#if comparison.unresolved_references.length}<p>{t.unresolved}: {comparison.unresolved_references.length}</p>{/if}
            <div class="item-evolution-raw">
              {#if comparison.old_present}<a href={rawItemUrl(hash, locale, oldCapture)}>{t.from}: {t.raw} ↗</a><a href={rawItemUrl(hash, locale, oldCapture, true)} download={`${hash}-${locale}-${oldCapture}.json`}>{t.from}: {t.download} ↓</a>{/if}
              {#if comparison.new_present}<a href={rawItemUrl(hash, locale, newCapture)}>{t.to}: {t.raw} ↗</a><a href={rawItemUrl(hash, locale, newCapture, true)} download={`${hash}-${locale}-${newCapture}.json`}>{t.to}: {t.download} ↓</a>{/if}
            </div>
            <button class="item-evolution-more" type="button" disabled={technicalLoading} aria-expanded={!!technical} on:click={loadTechnical}>{technical ? t.technicalHide : t.technical}</button>
            {#if technicalLoading}<p role="status">{t.technicalLoading}</p>{/if}
            {#if technical}<pre><code>{JSON.stringify({ direct_changes: technical.direct_changes, related_changes: technical.related_changes }, null, 2)}</code></pre>{/if}
          </div>
        {/if}
      {/if}
    {/if}
  {/if}
</div>
