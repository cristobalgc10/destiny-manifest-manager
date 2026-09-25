<script>
  import { onMount } from 'svelte';
  import { invalidateAll } from '$app/navigation';
  import { nextResets, observationCurrent, selectHome } from '$lib/home.js';
  import './home.css';

  export let data;

  let now = new Date();
  $: locale = data.locale;
  $: home = data.home;
  $: selection = selectHome(home, now);
  $: resets = nextResets(now);
  $: currentSources = selection.sources.filter((source) => source.status === 'published' && observationCurrent(source, home, now)).length;
  $: sourceCount = selection.sources.length;

  onMount(() => {
    now = new Date();
    const interval = setInterval(() => now = new Date(), 30_000);
    const refresh = setInterval(() => invalidateAll(), 300_000);
    let boundaryTimer;
    function refreshAtReset() {
      boundaryTimer = setTimeout(() => {
        now = new Date();
        invalidateAll();
        refreshAtReset();
      }, nextResets(new Date()).daily - new Date() + 1000);
    }
    refreshAtReset();
    return () => { clearInterval(interval); clearInterval(refresh); clearTimeout(boundaryTimer); };
  });

  const words = {
    es: {
      eyebrow: 'Observatorio / Destiny 2', title: 'El universo, hoy.',
      intro: 'Actividades y ofertas observadas tras el reset. Cada dato muestra cuándo lo vimos y de dónde procede.',
      noData: 'Aún no hay una captura pública disponible. Los contadores indican cuándo se espera el próximo reset.',
      partial: 'Fuentes del ciclo actual', old: 'Últimos datos disponibles', status: 'Estado de la captura',
      daily: 'Reset diario', weekly: 'Reset semanal', next: 'Próximo', wait: 'El reset ha llegado; esperamos los nuevos datos.',
      weeklyTitle: 'Hitos observados', weeklyIntro: 'Actividades con fecha de finalización publicada por Bungie.',
      noActivities: 'No hay hitos con fecha final observada para destacar.',
      vendorTitle: 'Inventario destacado', vendorIntro: 'Ofertas observadas, con sus variantes por clase cuando existen.',
      noVendor: 'Todavía no hay inventario observado para destacar.',
      stock: 'Ofertas observadas', offers: 'ofertas', moreActivities: 'Más actividades', moreVendors: 'Más vendedores',
      explore: 'Explorar el archivo', exploreText: 'Definiciones del Manifest, fichas de objetos y directorios.',
      activityDirectory: 'Directorio de actividades', vendorDirectory: 'Directorio de vendedores', objects: 'Objetos',
      observed: 'Observado', account: 'Observada con cuenta vinculada', classes: 'Clases',
      stale: 'Dato anterior al reset actual', unconfirmed: 'Observado sin confirmar la rotación',
      public: 'Fuente pública', linked: 'Cuenta vinculada', ends: 'Finaliza', details: 'Ver detalle',
      unknown: 'Nombre no resuelto', source: 'Origen', noCost: 'Coste no registrado', manifest: 'Manifest'
    },
    en: {
      eyebrow: 'Observatory / Destiny 2', title: 'The universe, today.',
      intro: 'Activities and offers observed after reset. Every record shows when and where it was observed.',
      noData: 'No public capture is available yet. The clocks show when the next reset is expected.',
      partial: 'Sources from this cycle', old: 'Latest available data', status: 'Capture status',
      daily: 'Daily reset', weekly: 'Weekly reset', next: 'Next', wait: 'Reset has arrived; waiting for new data.',
      weeklyTitle: 'Observed milestones', weeklyIntro: 'Activities with an end date published by Bungie.',
      noActivities: 'No observed milestone with an end date is available to feature.',
      vendorTitle: 'Featured inventory', vendorIntro: 'Observed offers, including class variants where present.',
      noVendor: 'No observed inventory is available to feature yet.',
      stock: 'Observed offers', offers: 'offers', moreActivities: 'More activities', moreVendors: 'More vendors',
      explore: 'Explore the archive', exploreText: 'Manifest definitions, item pages and directories.',
      activityDirectory: 'Activity directory', vendorDirectory: 'Vendor directory', objects: 'Items',
      observed: 'Observed', account: 'Observed with linked account', classes: 'Classes',
      stale: 'Data from before the current reset', unconfirmed: 'Observed without confirmed rotation',
      public: 'Public source', linked: 'Linked account', ends: 'Ends', details: 'View details',
      unknown: 'Unresolved name', source: 'Source', noCost: 'Cost not recorded', manifest: 'Manifest'
    }
  };
  $: t = words[locale];

  function displayDate(value) {
    if (!value) return '—';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return '—';
    return new Intl.DateTimeFormat(locale === 'es' ? 'es-ES' : 'en-GB', {
      day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit',
      timeZone: 'Europe/Madrid', timeZoneName: 'short'
    }).format(date);
  }

  function countdown(target) {
    const minutes = Math.max(0, Math.ceil((target - now) / 60_000));
    const days = Math.floor(minutes / 1440);
    const hours = Math.floor((minutes % 1440) / 60);
    const remaining = minutes % 60;
    return `${days ? `${days}d ` : ''}${String(hours).padStart(2, '0')}h ${String(remaining).padStart(2, '0')}m`;
  }

  function origin(row) {
    return row.scope === 'public' ? t.public : t.linked;
  }
</script>

<svelte:head>
  <title>{t.title} | Universo Destiny</title>
  <meta name="description" content={t.intro} />
</svelte:head>

<main class="home-page">
  <section class="home-hero" aria-labelledby="home-title">
    <div class="home-orbit" aria-hidden="true"><span></span><i></i></div>
    <div class="home-hero-copy">
      <p class="section-kicker">{t.eyebrow} <span class="home-pulse" aria-hidden="true"></span></p>
      <h1 id="home-title">{t.title}</h1>
      <p class="home-intro">{t.intro}</p>
      <div class="home-status" role="status">
        <span class:muted={!currentSources} class="home-status-dot"></span>
        <strong>{currentSources ? t.partial : home ? t.wait : t.old}</strong>
        <span>{currentSources} / {sourceCount || 6}</span>
      </div>
    </div>
    <div class="home-hero-aside">
      <span>UNIVERSO DESTINY / LIVE ARCHIVE</span>
      <strong>{home?.reset_day ?? '—'}</strong>
      <small>{t.status}</small>
    </div>
  </section>

  <div class="home-body">
    {#if data.unavailable}
      <p class="home-notice">{t.noData}</p>
    {:else if !currentSources}
      <p class="home-notice">{t.stale}. {t.observed}: {displayDate(selection.sources.map((source) => source.observed_at).filter(Boolean).sort().at(-1))}.</p>
    {/if}

    <section class="reset-strip" aria-label={t.next}>
      <article class="reset-card">
        <div><span class="reset-index">01 / {t.daily}</span><strong>{countdown(resets.daily)}</strong></div>
        <p>{t.next} · {displayDate(resets.daily)}</p>
      </article>
      <article class="reset-card">
        <div><span class="reset-index">02 / {t.weekly}</span><strong>{countdown(resets.weekly)}</strong></div>
        <p>{t.next} · {displayDate(resets.weekly)}</p>
      </article>
    </section>

    <div class="home-feature-grid">
      <section class="home-milestones" aria-labelledby="home-milestones-title">
        <div class="home-section-head"><div><p class="section-kicker">01 / ACTIVITIES</p><h2 id="home-milestones-title">{t.weeklyTitle}</h2></div><a href={`/activities?lang=${locale}`}>{t.moreActivities} ↗</a></div>
        <p class="home-section-intro">{t.weeklyIntro}</p>
        {#each selection.featuredActivities as activity, index (activity.hash)}
          <a class="milestone-row" href={`/activities/${activity.hash}?lang=${locale}`}>
            <span class="milestone-number">{String(index + 1).padStart(2, '0')}</span>
            <span class="milestone-icon">{#if activity.icon}<img src={activity.icon} alt="" />{:else}<span aria-hidden="true">✦</span>{/if}</span>
            <span class="milestone-main"><strong>{activity.name_missing ? `${t.unknown} · ${activity.hash}` : activity.name}</strong><small>{t.ends} · {displayDate(activity.end_date)}</small></span>
            <span class="milestone-arrow" aria-hidden="true">↗</span>
          </a>
          <p class="home-provenance" class:old={!observationCurrent(activity, home, now)}>{!observationCurrent(activity, home, now) ? t.stale : activity.freshness === 'observed_unconfirmed' ? t.unconfirmed : origin(activity)} · {t.observed} {displayDate(activity.observed_at)} · {t.manifest} #{activity.manifest_capture_id}</p>
        {:else}
          <p class="home-empty">{t.noActivities}</p>
        {/each}
      </section>

      <section class="home-vendor" aria-labelledby="home-vendor-title">
        <div class="home-section-head"><div><p class="section-kicker">02 / VENDORS</p><h2 id="home-vendor-title">{t.vendorTitle}</h2></div><a href={`/vendors?lang=${locale}`}>{t.moreVendors} ↗</a></div>
        {#if selection.featuredVendor}
          {@const vendor = selection.featuredVendor}
          <div class="featured-vendor-head">
            <div class="featured-vendor-mark">{#if vendor.icon}<img src={vendor.icon} alt="" />{:else}<span aria-hidden="true">UD</span>{/if}</div>
            <div><span class="featured-vendor-code">VENDOR / {vendor.hash}</span><h3>{vendor.name_missing ? `${t.unknown} · ${vendor.hash}` : vendor.name}</h3><p>{vendor.sales.length} {t.offers} · {origin(vendor)}</p></div>
            <a href={`/vendors/${vendor.hash}?lang=${locale}`} aria-label={`${t.details}: ${vendor.name}`}>↗</a>
          </div>
          <p class="home-provenance" class:old={!observationCurrent(vendor, home, now)}>{!observationCurrent(vendor, home, now) ? t.stale : vendor.freshness === 'observed_unconfirmed' ? t.unconfirmed : origin(vendor)} · {t.observed} {displayDate(vendor.observed_at)} · {t.manifest} #{vendor.manifest_capture_id}</p>
          <div class="featured-stock-label"><span>{t.stock}</span><small>01—{String(Math.min(vendor.sales.length, 6)).padStart(2, '0')}</small></div>
          <div class="featured-stock">
            {#each vendor.sales.slice(0, 6) as sale, index (`${sale.index}-${sale.item_hash}-${index}`)}
              <div class="stock-row">
                <span class="stock-icon">{#if sale.icon}<img src={sale.icon} alt="" />{:else}<span aria-hidden="true">✦</span>{/if}</span>
                <span class="stock-main"><strong>{sale.name_missing ? sale.item_hash : sale.name}</strong><small>{sale.costs.length ? sale.costs.map((cost) => `${cost.quantity ?? '?'} ${cost.name}`).join(' · ') : t.noCost}</small></span>
                <span class="stock-meta" class:old={!observationCurrent(sale, home, now)}>{!observationCurrent(sale, home, now) ? t.stale : sale.freshness === "observed_unconfirmed" ? t.unconfirmed : origin(sale)} | {t.observed} {displayDate(sale.observed_at)}</span>
                {#if !sale.current_cycle}<span class="stock-account old" title={t.stale}>◷</span>{/if}
              </div>
            {/each}
          </div>
          {#if vendor.sales.some((sale) => sale.account_observed)}<p class="home-provenance">◈ {t.account}</p>{/if}
        {:else}
          <p class="home-empty">{t.noVendor}</p>
        {/if}
      </section>
    </div>

    {#if selection.moreActivities.length || selection.moreVendors.length}
      <section class="home-quicklists" aria-label={t.explore}>
        <div>
          <p class="section-kicker">03 / {t.moreActivities}</p>
          {#each selection.moreActivities as activity (`${activity.source}-${activity.scope}-${activity.hash}`)}
            <a href={`/activities/${activity.hash}?lang=${locale}`}><strong>{activity.name}</strong><small>{t.observed} {displayDate(activity.observed_at)}</small><span aria-hidden="true">↗</span></a>
          {/each}
        </div>
        <div>
          <p class="section-kicker">04 / {t.moreVendors}</p>
          {#each selection.moreVendors as vendor (vendor.hash)}
            <a href={`/vendors/${vendor.hash}?lang=${locale}`}><strong>{vendor.name}</strong><small>{vendor.sales.length} {t.offers} · {t.observed} {displayDate(vendor.observed_at)}</small><span aria-hidden="true">↗</span></a>
          {/each}
        </div>
      </section>
    {/if}

    <section class="home-more" aria-label={t.explore}>
      <div class="home-section-head"><div><p class="section-kicker">05 / ARCHIVE</p><h2>{t.explore}</h2></div><p>{t.exploreText}</p></div>
      <div class="home-more-grid">
        <a href={`/activities?lang=${locale}`}><span>01</span><strong>{t.activityDirectory}</strong><small>{selection.moreActivities.length} {t.moreActivities.toLowerCase()}</small><b aria-hidden="true">↗</b></a>
        <a href={`/vendors?lang=${locale}`}><span>02</span><strong>{t.vendorDirectory}</strong><small>{selection.moreVendors.length} {t.moreVendors.toLowerCase()}</small><b aria-hidden="true">↗</b></a>
        <a href={`/items/253843484?lang=${locale}`}><span>03</span><strong>{t.objects}</strong><small>DESTINY MANIFEST</small><b aria-hidden="true">↗</b></a>
      </div>
    </section>
  </div>
</main>
