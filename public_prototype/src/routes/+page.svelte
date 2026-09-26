<script>
  import { onMount } from 'svelte';
  import { invalidateAll } from '$app/navigation';
  import { nextResets, formatCountdown, observationCurrent, selectHome } from '$lib/home.js';
  import { formatDetailDate } from '$lib/home-format.js';
  import './home.css';

  export let data;
  let now = new Date();
  let period = 'Ahora';
  let mode = 'all';
  $: locale = data.locale;
  $: home = data.home;
  $: selection = selectHome(home, now, { period, mode });
  $: resets = nextResets(now);
  $: currentSources = (home?.sources ?? []).filter((row) => row.status === 'published' && observationCurrent(row, home, now)).length;
  $: confirmedSources = (home?.sources ?? []).filter((row) => row.status === 'published' && observationCurrent(row, home, now) && row.freshness === 'confirmed_current').length;
  $: lastObserved = (home?.sources ?? []).map((row) => row.observed_at).filter(Boolean).sort().at(-1);
  $: copy = locale === 'es'
    ? { cycle: 'Ciclo actual', daily: 'Reinicio diario', weekly: 'Reinicio semanal', pending: 'Esperando nueva captura', observed: 'Última observación',
        search: '¿Qué quieres conseguir?', all: 'Todo', pve: 'PvE', pvp: 'PvP', activities: 'Actividades observadas', vendors: 'Vendedores con ofertas', sources: 'Fuentes del ciclo',
        rotation: 'En rotación esta semana', tower: 'Pasa por la Torre', allActivities: 'Todas las actividades', allVendors: 'Todos los vendedores',
        viewActivity: 'Ver actividad', viewInventory: 'Ver inventario', details: 'Ver detalles', offers: 'Ver ofertas',
        current: 'Observado este ciclo', old: 'Captura anterior', account: 'Observado con cuenta vinculada', public: 'Fuente pública',
        reward: 'Visible para la clase observada', location: 'Ubicación observada', noData: 'Todavía no hay una captura publicada.',
        editorial: 'Rotación semanal', activity: 'Actividad', vendor: 'Vendedor', xur: 'Xûr está aquí', stock: 'Ofertas observadas',
        emptyActivities: 'No hay actividades verificadas para este filtro.', emptyVendors: 'Aún no hay vendedores con ofertas observadas.',
        unconfirmed: 'rotación sin confirmar', weeklyHeadline: 'Hitos de esta semana', weeklySummary: 'Hitos observados desde el último reset', browseWeekly: 'Explorar rotación' }
    : { cycle: 'Current cycle', daily: 'Daily reset', weekly: 'Weekly reset', pending: 'Waiting for new capture', observed: 'Last observed',
        search: 'What are you looking for?', all: 'All', pve: 'PvE', pvp: 'PvP', activities: 'Observed activities', vendors: 'Vendors with offers', sources: 'Sources this cycle',
        rotation: 'This week in rotation', tower: 'Visit the Tower', allActivities: 'All activities', allVendors: 'All vendors',
        viewActivity: 'View activity', viewInventory: 'View inventory', details: 'View details', offers: 'View offers',
        current: 'Observed this cycle', old: 'Older capture', account: 'Observed with linked account', public: 'Public source',
        reward: 'Visible for observed class', location: 'Observed location', noData: 'No published capture yet.',
        editorial: 'Weekly rotation', activity: 'Activity', vendor: 'Vendor', xur: 'Xûr is here', stock: 'Observed offers',
        emptyActivities: 'No verified activities for this filter.', emptyVendors: 'No vendors with observed offers yet.',
        unconfirmed: 'rotation unconfirmed', weeklyHeadline: 'This week’s milestones', weeklySummary: 'Milestones observed since the last reset', browseWeekly: 'Explore rotation' };

  onMount(() => {
    let daily = nextResets(new Date()).daily.toISOString();
    const tick = setInterval(() => {
      now = new Date();
      const next = nextResets(now).daily.toISOString();
      if (next !== daily) { daily = next; invalidateAll(); }
    }, 1000);
    const refresh = setInterval(() => invalidateAll(), 300000);
    return () => { clearInterval(tick); clearInterval(refresh); };
  });

  function date(value) { return value ? formatDetailDate(value, locale) : '—'; }
  function isCurrent(row) { return observationCurrent(row, home, now); }
  function itemIcons(row) { return (row?.visible_rewards ?? []).filter((item) => item.icon).slice(0, 4); }
</script>

<svelte:head><title>{locale === 'es' ? 'Ahora en Destiny 2' : 'Now in Destiny 2'} | Universo Destiny</title><meta name="description" content={locale === 'es' ? 'Actividades, vendedores y ofertas observadas tras el reset de Destiny 2.' : 'Destiny 2 activities, vendors and offers observed after reset.'} /></svelte:head>

<main class="live-home">
  <section class="live-cycle-bar" aria-label={copy.cycle}>
    <div class="cycle-state"><span class:amber={confirmedSources === 0} class="live-dot" aria-hidden="true"></span><strong>{copy.cycle}</strong><small>{currentSources ? `${currentSources}/6 ${copy.sources.toLowerCase()} · ${confirmedSources ? copy.current : copy.unconfirmed}` : copy.pending}</small></div>
    <div class="cycle-countdown"><span>{copy.daily}</span><strong aria-live="off">{formatCountdown(resets.daily, now)}</strong></div>
    <div class="cycle-countdown"><span>{copy.weekly}</span><strong aria-live="off">{formatCountdown(resets.weekly, now)}</strong></div>
    <p>{copy.observed}: {date(lastObserved)}</p>
  </section>

  <section class="live-toolbar" aria-label={locale === 'es' ? 'Explorar el ciclo' : 'Explore the cycle'}>
    <form action="/search" method="GET" role="search" class="live-search"><input type="hidden" name="lang" value={locale} /><span aria-hidden="true">⌕</span><input type="search" name="q" minlength="2" maxlength="120" placeholder={copy.search} aria-label={copy.search} /><button type="submit" aria-label={locale === 'es' ? 'Buscar' : 'Search'}>↗</button></form>
    <div class="live-tabs" aria-label={locale === 'es' ? 'Periodo' : 'Period'}>{#each ['Ahora', 'Hoy', 'Esta semana', 'Todo'] as value}<button type="button" class:active={period === value} on:click={() => period = value}>{locale === 'en' ? ({ Ahora: 'Now', Hoy: 'Today', 'Esta semana': 'This week', Todo: 'All' })[value] : value}</button>{/each}</div>
    <div class="live-tabs mode-tabs" aria-label={locale === 'es' ? 'Modo de actividad' : 'Activity mode'}>{#each [['all', copy.all], ['pve', copy.pve], ['pvp', copy.pvp]] as [value, title]}<button type="button" class:active={mode === value} on:click={() => mode = value}>{title}</button>{/each}</div>
    <div class="live-totals"><span><b>{home?.counts?.activities ?? 0}</b><small>{copy.activities}</small></span><span><b>{home?.counts?.vendors ?? 0}</b><small>{copy.vendors}</small></span><span><b>{currentSources}/6</b><small>{copy.sources}</small></span></div>
  </section>

  {#if data.unavailable}<p class="live-alert">{copy.noData}</p>{:else if !currentSources}<p class="live-alert">{copy.pending} · {copy.observed}: {date(lastObserved)}</p>{/if}

  <section class="live-feature-grid" aria-label={locale === 'es' ? 'Destacados' : 'Highlights'}>
    {#if selection.editorial}{@const activity = selection.editorial}
      <article class="feature-card feature-editorial" style:background-image={activity.image ? `linear-gradient(90deg, #06161fe8 4%, #06161f99 48%, #06161f22 100%), url('${activity.image}')` : ''}>
        <div class="feature-top"><span>✦ &nbsp;{copy.editorial}</span><span>{isCurrent(activity) ? copy.current : copy.old}</span></div>
        <div class="feature-copy"><h1>{copy.weeklyHeadline}</h1><p>{home?.counts?.activities ?? 0} {copy.weeklySummary.toLowerCase()}.</p>
          <div class="feature-quick-links">{#each selection.featuredActivities as milestone}<a href={`/activities/${milestone.hash}?lang=${locale}`}>{milestone.name} ↗</a>{/each}</div></div>
        <div class="feature-bottom"><a class="gold-action" href={`/activities?lang=${locale}`}>{copy.browseWeekly} &nbsp;↗</a><small>{date(activity.observed_at)} · {activity.scope === 'public' ? copy.public : copy.account}</small></div>
      </article>
    {:else}<article class="feature-card feature-empty"><span>{copy.editorial}</span><p>{copy.emptyActivities}</p></article>{/if}

    {#if selection.heroActivity}{@const activity = selection.heroActivity}
      <article class="feature-card feature-activity" style:background-image={activity.image ? `linear-gradient(0deg, #06161ff5 2%, #06161f77 68%, #06161f33), url('${activity.image}')` : ''}>
        <div class="feature-top"><span>♜ &nbsp;{copy.activity}{activity.mode ? ` · ${activity.mode.toUpperCase()}` : ''}</span>{#if activity.icon}<img class="feature-emblem" src={activity.icon} alt="" />{/if}</div>
        <div class="feature-copy"><h2>{activity.name}</h2><p>{activity.end_date ? `${locale === 'es' ? 'Fin declarado' : 'Declared end'} · ${date(activity.end_date)}` : copy.current}</p>
          {#if itemIcons(activity).length}<div class="item-icons" aria-label={copy.reward}>{#each itemIcons(activity) as item}<a href={`/items/${item.item_hash}?lang=${locale}`} title={item.name}><img src={item.icon} alt={item.name} /></a>{/each}</div><small>{copy.reward}</small>{/if}</div>
        <div class="feature-bottom"><a class="gold-action" href={`/activities/${activity.hash}?lang=${locale}`}>{copy.viewActivity} &nbsp;↗</a><small>{date(activity.observed_at)}</small></div>
      </article>
    {:else}<article class="feature-card feature-empty"><span>{copy.activity}</span><p>{copy.emptyActivities}</p></article>{/if}

    {#if selection.featuredVendor}{@const vendor = selection.featuredVendor}
      <article class="feature-card feature-vendor" style:background-image={vendor.background ? `linear-gradient(90deg, #06161ff2 8%, #06161f88 55%, #06161f66), url('${vendor.background}')` : ''}>
        {#if vendor.image}<img class="vendor-portrait" src={vendor.image} alt="" />{/if}
        <div class="feature-top"><span>✥ &nbsp;{copy.vendor}</span><span>{isCurrent(vendor) ? copy.current : copy.old}</span></div>
        <div class="feature-copy"><h2>{vendor.hash === '2190858386' && isCurrent(vendor) && vendor.location ? copy.xur : vendor.name}</h2><p>{vendor.subtitle || vendor.name}</p><small>{vendor.location ? `${copy.location} · ${vendor.location}` : `${copy.observed} · ${date(vendor.observed_at)}`}</small>
          <div class="item-icons" aria-label={copy.stock}>{#each vendor.sales.slice(0, 4) as sale}<a href={`/items/${sale.item_hash}?lang=${locale}`} title={sale.name}>{#if sale.icon}<img src={sale.icon} alt={sale.name} />{:else}<span>✦</span>{/if}</a>{/each}</div><small>{vendor.sale_count} {copy.stock.toLowerCase()} · {vendor.scope === 'public' ? copy.public : copy.account}</small></div>
        <div class="feature-bottom"><a class="gold-action" href={`/vendors/${vendor.hash}?lang=${locale}`}>{copy.viewInventory} &nbsp;↗</a><small>{date(vendor.observed_at)}</small></div>
      </article>
    {:else}<article class="feature-card feature-empty"><span>{copy.vendor}</span><p>{copy.emptyVendors}</p></article>{/if}
  </section>

  <section class="live-section"><div class="live-section-head"><h2><span>✥</span>{copy.rotation}</h2><a href={`/activities?lang=${locale}`}>{copy.allActivities} ↗</a></div><div class="rotation-grid">
    {#each selection.rotationActivities as activity (activity.hash)}
      <article class="rotation-card"><a href={`/activities/${activity.hash}?lang=${locale}`} class="rotation-art" style:background-image={activity.image ? `url('${activity.image}')` : ''} aria-label={`${copy.details}: ${activity.name}`}></a><div class="rotation-body"><small>{copy.activity} · {isCurrent(activity) ? copy.current : copy.old}</small><h3>{activity.name}</h3><div class="item-icons" aria-label={copy.reward}>{#each itemIcons(activity) as item}<a href={`/items/${item.item_hash}?lang=${locale}`} title={item.name}><img src={item.icon} alt={item.name} /></a>{/each}</div><div class="rotation-foot"><span>{date(activity.observed_at)}</span><a href={`/activities/${activity.hash}?lang=${locale}`}>{copy.details} ↗</a></div></div></article>
    {:else}<p class="live-empty">{copy.emptyActivities}</p>{/each}
  </div></section>

  <section class="live-section"><div class="live-section-head"><h2><span>♜</span>{copy.tower}</h2><a href={`/vendors?lang=${locale}`}>{copy.allVendors} ↗</a></div><div class="tower-grid">
    {#each selection.towerVendors as vendor (vendor.hash)}
      <a class="tower-card" href={`/vendors/${vendor.hash}?lang=${locale}`}>{#if vendor.image}<img class="tower-portrait" src={vendor.image} alt="" />{/if}<div><h3>{vendor.name}</h3><p>{vendor.subtitle}</p><div class="item-icons">{#each vendor.sales.slice(0, 4) as sale}{#if sale.icon}<img src={sale.icon} alt="" />{/if}{/each}</div><small><i></i>{vendor.sale_count} {copy.stock.toLowerCase()}</small></div><span class="tower-link">{copy.offers} ↗</span></a>
    {:else}<p class="live-empty">{copy.emptyVendors}</p>{/each}
  </div></section>
</main>
