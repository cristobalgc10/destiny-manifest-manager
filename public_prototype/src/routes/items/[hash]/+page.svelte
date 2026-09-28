<script>
  import ItemSources from '$lib/ItemSources.svelte';
  import RawItemJson from '$lib/RawItemJson.svelte';
  import ItemEvolution from '$lib/ItemEvolution.svelte';
  import { itemSections } from '$lib/item-detail.js';
  import './item.css';

  export let data;
  $: item = data.item;
  $: locale = data.locale;
  $: t = locale === 'es' ? {
    items: 'Objetos', identity: 'Definición del Manifest', stats: 'Características', configuration: 'Ventajas y configuración',
    context: 'Contexto e historia', evolution: 'Evolución', raw: 'JSON del Manifest', base: 'Valores base de la definición. Tu copia puede variar.',
    initial: 'Entrada inicial', reusable: 'Opciones reutilizables', randomized: 'Opciones aleatorias posibles', noOptions: 'No hay opciones registradas',
    lore: 'Historia', missing: 'Dato sin resolver en esta captura',
    retired: 'Este objeto no está en la captura vigente. Se muestra su última definición conservada.',
    capture: 'Captura', class: ['Titán', 'Cazador', 'Hechicero'], energy: 'Coste de energía',
    ammo: ['Sin tipo', 'Principal', 'Especial', 'Pesada'], plugCategory: 'Categoría de componente',
    configKicker: 'MANIFEST / CONFIGURACIÓN', historyKicker: 'MANIFEST / HISTORIAL'
  } : {
    items: 'Items', identity: 'Manifest definition', stats: 'Properties', configuration: 'Perks and configuration',
    context: 'Context and lore', evolution: 'Evolution', raw: 'Manifest JSON', base: 'Base definition values. Your copy may differ.',
    initial: 'Initial entry', reusable: 'Reusable options', randomized: 'Possible random options', noOptions: 'No options recorded',
    lore: 'Lore', missing: 'Unresolved in this capture',
    retired: 'This item is absent from the current capture. Its last retained definition is shown.',
    capture: 'Capture', class: ['Titan', 'Hunter', 'Warlock'], energy: 'Energy cost',
    ammo: ['Unspecified', 'Primary', 'Special', 'Heavy'], plugCategory: 'Plug category',
    configKicker: 'MANIFEST / CONFIGURATION', historyKicker: 'MANIFEST / HISTORY'
  };
  $: sections = itemSections(item);
  $: sectionLabels = { sources: locale === 'es' ? 'Dónde conseguirlo' : 'Where to get it', stats: t.stats,
    configuration: t.configuration, context: t.context, evolution: t.evolution, raw: t.raw };
  $: displayStats = (item.stats ?? []).filter((stat) => Number.isFinite(stat.value) && (stat.value !== 0 || stat.display_maximum));
  $: hasConfiguration = (item.sockets?.length || item.perks?.length || item.context?.plug_category_hash);
  let rawExpanded = false;
  let evolutionExpanded = false;
</script>

<svelte:head>
  <title>{item.name} | Universo Destiny</title>
  <meta name="description" content={`${item.name} · ${item.item_type || t.identity} · ${t.capture} ${item.manifest_capture_id}`} />
</svelte:head>

<main class="item-page">
  <nav class="item-breadcrumb" aria-label={locale === 'es' ? 'Ruta de navegación' : 'Breadcrumb'}>
    <a href={`/?lang=${locale}`}>{locale === 'es' ? 'Inicio' : 'Home'}</a><span>/</span>
    <a href={`/search?kind=item&lang=${locale}`}>{t.items}</a><span>/</span><span>{item.name}</span>
  </nav>

  <section class="item-hero" class:without-art={!item.image} aria-labelledby="item-title">
    {#if item.image}<div class="item-hero-art"><img src={item.image} alt={item.name} /></div>{/if}
    <div class="item-hero-copy">
      <p class="item-kicker">DESTINY 2 · {t.identity} / {item.hash}</p>
      {#if item.is_current === false}<p class="item-retired">{t.retired}</p>{/if}
      <div class="item-title-row">
        {#if item.icon}<img class="item-icon" src={item.icon} alt="" />{/if}
        <div><p class="item-type">{[item.tier, item.item_type].filter(Boolean).join(' · ') || t.identity}</p><h1 id="item-title">{item.name}</h1></div>
      </div>
      {#if item.flavor_text}<p class="item-flavor">“{item.flavor_text}”</p>{/if}
      {#if item.description}<p class="item-description">{item.description}</p>{/if}
      <div class="item-tags">
        {#if item.traits?.damage && !item.traits.damage.unresolved}<span>{#if item.traits.damage.icon}<img src={item.traits.damage.icon} alt="" />{/if}{item.traits.damage.name}</span>{/if}
        {#if item.traits?.ammo_type}<span>{t.ammo[item.traits.ammo_type] ?? item.traits.ammo_type}</span>{/if}
        {#if Number.isInteger(item.class_type) && item.class_type >= 0 && item.class_type <= 2}<span>{t.class[item.class_type]}</span>{/if}
        {#if item.context?.energy_cost !== null && item.context?.energy_cost !== undefined}<span>{t.energy}: {item.context.energy_cost}</span>{/if}
      </div>
    </div>
    <span class="item-hero-capture">MANIFEST / {t.capture} {item.manifest_capture_id}</span>
  </section>

  <nav class="item-section-nav" aria-label={locale === 'es' ? 'Secciones del objeto' : 'Item sections'}>
    {#each sections as section, index}<a href={`#${section}`} on:click={() => { if (section === 'raw') rawExpanded = true; if (section === 'evolution') evolutionExpanded = true; }}>{String(index + 1).padStart(2, '0')} / {sectionLabels[section]}</a>{/each}
  </nav>

  <div class="item-content">
    <ItemSources sources={item.sources ?? []} {locale} />

    {#if displayStats.length}
      <section id="stats" class="item-panel" aria-labelledby="stats-title">
        <div class="item-panel-heading"><div><p class="item-kicker">MANIFEST / BASE</p><h2 id="stats-title">{t.stats}</h2></div><span>{displayStats.length}</span></div>
        <p class="item-note">{t.base}</p>
        <div class="item-stats">
          {#each displayStats as stat}
            <div class="item-stat"><span>{stat.unresolved ? `${stat.hash} · ${t.missing}` : stat.name}</span>
              {#if stat.display_maximum === 100 && stat.value >= 0 && stat.value <= 100}<div class="item-stat-track" aria-hidden="true"><i style={`width:${stat.value}%`}></i></div>{/if}
              <strong>{stat.value}</strong></div>
          {/each}
        </div>
      </section>
    {/if}

    {#if hasConfiguration}
      <section id="configuration" class="item-panel" aria-labelledby="configuration-title">
        <div class="item-panel-heading"><div><p class="item-kicker">{t.configKicker}</p><h2 id="configuration-title">{t.configuration}</h2></div></div>
        {#if item.perks?.length}
          <div class="item-perks">
            {#each item.perks as perk}<article class="item-perk"><div>{#if perk.icon}<img src={perk.icon} alt="" loading="lazy" />{/if}<h3>{perk.unresolved ? `${perk.hash} · ${t.missing}` : perk.name}</h3></div>{#if perk.description}<p>{perk.description}</p>{/if}</article>{/each}
          </div>
        {/if}
        {#if item.sockets?.length}
          <div class="item-socket-grid">
            {#each item.sockets as socket}<article class="item-socket">
              <span class="item-socket-index">SOCKET / {String(socket.index + 1).padStart(2, '0')}</span>
              {#if socket.initial}<div class="item-socket-initial">{#if socket.initial.icon}<img src={socket.initial.icon} alt="" loading="lazy" />{/if}<div><small>{t.initial}</small><strong>{socket.initial.unresolved ? `${socket.initial.hash} · ${t.missing}` : socket.initial.name}</strong><p>{socket.initial.description}</p></div></div>{/if}
              {#each [[t.reusable, socket.reusable ?? []], [t.randomized, socket.randomized ?? []]] as [heading, options]}
                {#if options.length}<details><summary>{heading} · {options.length}</summary><ul>{#each options as option}<li>{#if option.icon}<img src={option.icon} alt="" loading="lazy" />{/if}<span>{option.unresolved ? `${option.hash} · ${t.missing}` : option.name}</span></li>{/each}</ul></details>{/if}
              {/each}
            </article>{/each}
          </div>
        {/if}
        {#if item.context?.plug_category_hash}<p class="item-note">{t.energy}: {item.context.energy_cost ?? '—'} · {t.plugCategory} {item.context.plug_category_hash}</p>{/if}
      </section>
    {/if}

    {#if sections.includes('context')}
      <section id="context" class="item-panel item-context" aria-labelledby="context-title">
        <div class="item-panel-heading"><div><p class="item-kicker">DESTINY 2 / LORE</p><h2 id="context-title">{t.context}</h2></div></div>
        {#if item.description}<p>{item.description}</p>{/if}
        {#if item.context?.note}<p class="item-context-note">{item.context.note}</p>{/if}
        {#if item.context?.lore}<details><summary>{t.lore}</summary><p class="item-lore-text">{item.context.lore}</p></details>{/if}
      </section>
    {/if}

    <section id="evolution" class="item-panel" aria-labelledby="evolution-title">
      <div class="item-panel-heading"><div><p class="item-kicker">{t.historyKicker}</p><h2 id="evolution-title">{t.evolution}</h2></div></div>
      <ItemEvolution hash={item.hash} {locale} bind:expanded={evolutionExpanded} />
    </section>

    <RawItemJson hash={item.hash} capture={item.manifest_capture_id} {locale} index={String(sections.indexOf('raw') + 1).padStart(2, '0')} bind:expanded={rawExpanded} />
  </div>
</main>
