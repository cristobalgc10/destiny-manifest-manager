<script>
  import Seo from '$lib/Seo.svelte';
  import { onMount } from 'svelte';
  import VendorInventory from '$lib/VendorInventory.svelte';
  import VendorHistory from '$lib/VendorHistory.svelte';
  import VendorGlyph from '$lib/VendorGlyph.svelte';
  import { vendorHref, vendorTimeState, vendorAvailabilityLabel } from '$lib/vendor-detail.js';
  import { formatDetailDate } from '$lib/home-format.js';
  import './vendor.css';
  export let data;
  let nowMs = Date.now();
  onMount(() => {
    const refresh = () => nowMs = Date.now();
    const interval = setInterval(refresh, 1000);
    document.addEventListener('visibilitychange', refresh);
    window.addEventListener('pageshow', refresh);
    return () => { clearInterval(interval); document.removeEventListener('visibilitychange', refresh); window.removeEventListener('pageshow', refresh); };
  });
  $: ({ vendor, locale, day, tab, history, recentHistory, historyPage, historyUnavailable } = data);
  $: es = locale === 'es';
  $: definition = vendor?.scope === 'definition';
  $: timeState = vendorTimeState(vendor, nowMs, !!day);
  $: availabilityLabel = vendorAvailabilityLabel(vendor, locale, nowMs, !!day);
  $: tabs = [{ key: 'inventory', es: 'Inventario', en: 'Inventory' }, { key: 'details', es: 'Detalles', en: 'Details' },
    { key: 'location', es: 'Ubicación', en: 'Location' }, { key: 'history', es: 'Historial', en: 'History' }];
  $: date = (value) => formatDetailDate(value, locale);
  function duration(seconds) {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor(seconds % 86400 / 3600);
    const minutes = Math.floor(seconds % 3600 / 60);
    return `${days}d ${String(hours).padStart(2, '0')}h ${String(minutes).padStart(2, '0')}m ${String(seconds % 60).padStart(2, '0')}s`;
  }
</script>

<Seo {locale} path={`/vendors/${vendor?.hash ?? ''}`} feed={vendor?.hash ? { path: `/feeds/vendors/${vendor.hash}.xml`, title: `Universo Destiny · ${vendor.name}` } : null} title={vendor?.name ?? (es ? 'Vendedor' : 'Vendor')} image={vendor?.background || vendor?.image || vendor?.icon}
  description={[vendor?.name, vendor?.subtitle, vendor?.location, es ? 'Inventario de vendedor de Destiny 2 observado, con fecha y origen.' : 'Observed Destiny 2 vendor inventory, with date and source.'].filter(Boolean).join(' · ')} />
<main class="vendor-page">
  <nav class="vendor-breadcrumb" aria-label={es ? 'Ruta' : 'Breadcrumb'}><a href={`/?lang=${locale}`}>{es ? 'Inicio' : 'Home'}</a><span>/</span><a href={`/vendors?lang=${locale}`}>{es ? 'Vendedores' : 'Vendors'}</a><span>/</span><span>{vendor.name}</span></nav>
  <header class="vendor-hero" class:vendor-hero-background={!!vendor.background}>
    {#if vendor.image || vendor.background}<div class="vendor-hero-art" style:background-image={`url('${vendor.background || vendor.image}')`} role="img" aria-label={vendor.name}></div>{/if}
    <div class="vendor-hero-copy"><p class="vendor-kicker">DESTINY 2 · {es ? 'VENDEDOR' : 'VENDOR'} / {vendor.hash}</p>
      <div class="vendor-title" class:vendor-title-long={vendor.name?.length > 8}>{#if vendor.icon}<img src={vendor.icon} alt="" />{/if}<h1>{vendor.name}</h1></div>
      {#if vendor.subtitle}<p class="vendor-subtitle">{vendor.subtitle}</p>{/if}
      {#if vendor.location}<p class="vendor-hero-location"><VendorGlyph kind="pin" />{vendor.location}</p>{/if}
    </div>
  </header>
  {#if day}<div class="vendor-day-banner"><strong>{es ? 'Inventario observado el' : 'Inventory observed on'} {day}</strong><a href={vendorHref(vendor.hash, {locale})}>{es ? 'Volver al inventario actual' : 'Back to current inventory'}</a></div>{/if}
  <div class="vendor-status">
    <span><small>{es ? 'OBSERVADO' : 'OBSERVED'}</small><strong>{date(vendor.observed_at) || (es ? 'No registrado' : 'Not recorded')}</strong></span>
    <span><small>{es ? 'UBICACIÓN' : 'LOCATION'}</small><strong>{vendor.location || (es ? 'No registrada' : 'Not recorded')}</strong></span>
    <span><small class="vendor-status-label"><VendorGlyph kind="refresh" />{es ? 'PRÓXIMA RENOVACIÓN OBSERVADA' : 'NEXT OBSERVED REFRESH'}</small><strong>{#if timeState.mode === 'countdown'}{duration(timeState.seconds)}{:else if timeState.mode === 'pending'}{es ? 'Pendiente de nueva captura' : 'Awaiting new capture'}{:else if timeState.mode === 'absolute'}{vendor.refreshes?.length ? date(vendor.refreshes[0].at) : (es ? 'No registrada' : 'Not recorded')}{:else}{es ? 'No registrada' : 'Not recorded'}{/if}</strong></span>
  </div>
  {#if definition}<p class="vendor-notice">{es ? 'Definición del Manifest. Disponibilidad no comprobada.' : 'Manifest definition. Availability unverified.'}</p>
  {:else if vendor.availability?.status === 'unavailable'}<p class="vendor-notice"><strong>{availabilityLabel}.</strong> {es ? 'El inventario conserva ofertas observadas; no indica ofertas accesibles ahora.' : 'The inventory retains observed offers; it does not indicate offers accessible now.'}</p>
  {:else if !day && (!vendor.current_cycle || vendor.freshness !== 'confirmed_current' || vendor.scope !== 'public')}<p class="vendor-notice">{es ? 'Esta observación no confirma disponibilidad actual para todos los jugadores.' : 'This observation does not confirm current availability for all players.'}</p>{/if}
  <nav class="vendor-tabs" aria-label={es ? 'Secciones del vendedor' : 'Vendor sections'}>
    {#each tabs as entry}<a href={vendorHref(vendor.hash, {locale, day, tab: entry.key})} aria-current={tab === entry.key ? 'page' : undefined}>{#if entry.key === 'history'}<VendorGlyph kind="history" />{/if}{es ? entry.es : entry.en}</a>{/each}
  </nav>
  <div class="vendor-layout">
    <div class="vendor-primary">
      {#if tab === 'inventory'}
        <section class="vendor-panel"><p class="vendor-kicker">{es ? 'OFERTAS OBSERVADAS' : 'OBSERVED OFFERS'}</p><h2>{es ? 'Inventario' : 'Inventory'} <span>{vendor.sales?.length ?? 0}</span></h2><VendorInventory sales={vendor.sales || []} {locale} /></section>
      {:else if tab === 'details'}
        <section class="vendor-panel"><p class="vendor-kicker">DESTINY 2 / {vendor.hash}</p><h2>{es ? 'Detalles' : 'Details'}</h2>
          {#if vendor.description}<p class="vendor-description">{vendor.description}</p>{/if}
          <dl class="vendor-facts"><div><dt>{es ? 'Observado' : 'Observed'}</dt><dd>{date(vendor.observed_at)}</dd></div><div><dt>{es ? 'Disponibilidad' : 'Availability'}</dt><dd>{availabilityLabel}</dd></div></dl>
          <h3>{es ? 'Cobertura' : 'Coverage'}</h3><ul class="vendor-coverage">{#each vendor.coverage || [] as source}<li>{source.source} / {source.scope}: {source.vendor_present ? (es ? 'Vendedor observado' : 'Vendor observed') : source.published ? (es ? 'Fuente publicada sin vendedor' : 'Published source without vendor') : (es ? 'Sin captura publicada' : 'No published capture')}</li>{/each}</ul>
          {#if vendor.refreshes?.length}<h3>{es ? 'Fechas declaradas' : 'Declared dates'}</h3><ul class="vendor-coverage">{#each vendor.refreshes as refresh}<li>{date(refresh.at)} · {refresh.source} / {refresh.scope}</li>{/each}</ul>{/if}
        </section>
      {:else if tab === 'location'}
        <section class="vendor-panel"><p class="vendor-kicker">DESTINY 2 / {vendor.hash}</p><h2>{es ? 'Ubicación' : 'Location'}</h2>
          {#if vendor.location}<p class="vendor-description">{vendor.location} <small>· {vendor.location_scope === 'account' ? (es ? 'Cuenta vinculada' : 'Linked account') : (es ? 'Fuente pública' : 'Public source')}</small></p>{#if vendor.background}<img class="vendor-location-art" src={vendor.background} alt="" />{/if}
          {:else}<p class="vendor-empty">{es ? 'Ubicación no registrada en esta captura.' : 'Location not recorded in this capture.'}</p>{/if}
        </section>
      {:else}
        <section class="vendor-panel"><p class="vendor-kicker">DESTINY 2 / {vendor.hash}</p><h2>{es ? 'Historial de capturas' : 'Capture history'}</h2><VendorHistory {history} hash={vendor.hash} {locale} selectedDay={day} page={historyPage} unavailable={historyUnavailable} /></section>
      {/if}
    </div>
    <aside class="vendor-sidebar">
      {#if vendor.description || vendor.subtitle || vendor.faction}<section class="vendor-side-panel vendor-about-panel"><p class="vendor-kicker">{es ? 'CONTEXTO' : 'CONTEXT'}</p><h2>{es ? 'Sobre el vendedor' : 'About the vendor'}</h2>
        <div class="vendor-about-identity">{#if vendor.icon}<img src={vendor.icon} alt="" />{/if}<div><strong>{vendor.name}</strong>{#if vendor.subtitle}<small>{vendor.subtitle}</small>{/if}</div></div>
        {#if vendor.description}<p>{vendor.description}</p>{/if}
        {#if vendor.faction}<div class="vendor-faction"><small>{es ? 'FACCIÓN' : 'FACTION'}</small><div>{#if vendor.faction.icon}<img src={vendor.faction.icon} alt="" />{/if}<strong>{vendor.faction.name}</strong></div>{#if vendor.faction.description}<p>{vendor.faction.description}</p>{/if}</div>{/if}
      </section>{/if}
      <section class="vendor-side-panel"><p class="vendor-kicker">{es ? 'ARCHIVO' : 'ARCHIVE'}</p><h2 class="vendor-icon-title"><VendorGlyph kind="history" />{es ? 'Capturas recientes' : 'Recent captures'}</h2>
        {#if recentHistory?.length}<div class="vendor-recent">{#each recentHistory as entry}<a href={vendorHref(vendor.hash, {locale, day: entry.reset_day})}><span class="vendor-recent-meta"><strong class="vendor-date-icon"><VendorGlyph kind="history" />{entry.reset_day}</strong>{#if entry.location}<span class="vendor-recent-place"><VendorGlyph kind="pin" />{entry.location}</span>{/if}</span><span>{entry.sale_count} {es ? 'ofertas observadas' : 'observed offers'}</span></a>{/each}</div>
        {:else}<p>{historyUnavailable ? (es ? 'No se pudo cargar.' : 'Could not load.') : (es ? 'Sin capturas registradas.' : 'No captures recorded.')}</p>{/if}
        <a class="vendor-history-link" href={vendorHref(vendor.hash, {locale, day, tab: 'history'})}>{es ? 'Ver historial' : 'View history'} ↗</a>
      </section>
    </aside>
  </div>
</main>
