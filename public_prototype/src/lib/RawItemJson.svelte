<script>
  import { rawItemUrl } from './item-detail.js';
  import './raw-item-json.css';

  export let hash;
  export let capture;
  export let locale;
  export let index = '04';
  export let expanded = false;

  let rawJson = '';
  let error = '';
  let loading = false;
  let requestedUrl = '';

  const copy = {
    es: {
      title: 'JSON del Manifest', note: 'Definición completa del objeto, tal como se conservó en esta captura e idioma.',
      show: 'Mostrar JSON', hide: 'Ocultar JSON', download: 'Descargar JSON', loading: 'Cargando definición…',
      error: 'No se pudo cargar la definición.', retry: 'Reintentar', type: 'DestinyInventoryItemDefinition', captureLabel: 'CAPTURA'
    },
    en: {
      title: 'Manifest JSON', note: 'Complete item definition as retained in this capture and language.',
      show: 'Show JSON', hide: 'Hide JSON', download: 'Download JSON', loading: 'Loading definition…',
      error: 'The definition could not be loaded.', retry: 'Retry', type: 'DestinyInventoryItemDefinition', captureLabel: 'CAPTURE'
    }
  };
  $: t = copy[locale];
  $: url = rawItemUrl(hash, locale, capture);
  $: downloadUrl = rawItemUrl(hash, locale, capture, true);
  $: if (expanded && url !== requestedUrl && typeof window !== 'undefined') loadRaw(url);

  async function loadRaw(requestUrl) {
    requestedUrl = requestUrl;
    rawJson = '';
    error = '';
    loading = true;
    try {
      const response = await fetch(requestUrl);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const body = await response.text();
      if (requestUrl === url) rawJson = body;
    } catch {
      if (requestUrl === url) error = t.error;
    } finally {
      if (requestUrl === url) loading = false;
    }
  }
</script>

<section class="raw-item" aria-labelledby="raw-json-title">
  <div class="raw-item-heading">
    <div><small>{index} / {t.type}</small><h2 id="raw-json-title">{t.title}</h2><p>{t.note}</p></div>
    <div class="raw-item-actions">
      <a href={downloadUrl} download={`${hash}-${locale}-capture-${capture}.json`}>{t.download} ↓</a>
      <button type="button" aria-expanded={expanded} aria-controls="raw-json-content" on:click={() => expanded = !expanded}>{expanded ? t.hide : t.show} {expanded ? '−' : '+'}</button>
    </div>
  </div>
  <div id="raw-json-content" class="raw-item-content" hidden={!expanded}>
    {#if expanded}
      <div class="raw-item-meta"><span>{t.type}</span><span>{locale.toUpperCase()} / {t.captureLabel} {capture} / {hash}</span></div>
      {#if loading}<p role="status">{t.loading}</p>
      {:else if error}<p role="alert">{error} <button type="button" on:click={() => requestedUrl = ''}>{t.retry}</button></p>
      {:else}<pre><code>{rawJson}</code></pre>{/if}
    {/if}
  </div>
</section>
