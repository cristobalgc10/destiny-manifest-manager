<script>
  import Seo from '$lib/Seo.svelte';
  import { onMount, tick } from 'svelte';
  import ItemOverview from '$lib/ItemOverview.svelte';
  import ItemPerkInspection from '$lib/ItemPerkInspection.svelte';
  import { socketGroups } from '$lib/item-perk-selection.js';
  import ItemSources from '$lib/ItemSources.svelte';
  import RawItemJson from '$lib/RawItemJson.svelte';
  import ItemEvolution from '$lib/ItemEvolution.svelte';
  import { itemTabs, itemTabFromHash } from '$lib/item-detail.js';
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
  $: tabs = itemTabs(item);
  $: tabLabels = locale === 'es'
    ? { summary: 'Resumen', perks: 'Ventajas', lore: 'Lore', versions: 'Versiones', sources: 'Obtención' }
    : { summary: 'Overview', perks: 'Perks', lore: 'Lore', versions: 'Versions', sources: 'Acquisition' };
  $: hasConfiguration = (item.sockets?.length || item.perks?.length || item.context?.plug_category_hash);
  $: hasInspectableSockets = !!socketGroups(item).primary;
  $: visiblePerks = (item.perks ?? []).filter((perk) =>
    !perk.unresolved && perk.name && !/^\d+$/.test(perk.name));
  let activeTab = 'summary';
  let rawExpanded = false;
  let evolutionExpanded = false;

  async function openTab(tab) {
    if (!tabs.includes(tab)) return;
    activeTab = tab;
    if (tab === 'versions') evolutionExpanded = true;
    if (typeof window !== 'undefined') {
      window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}#${tab}`);
      await tick();
      document.querySelector('.item-section-nav')?.scrollIntoView({ block: 'start' });
    }
  }

  onMount(() => {
    const fromHash = () => {
      const tab = itemTabFromHash(window.location.hash);
      if (window.location.hash === '#raw') rawExpanded = true;
      if (tabs.includes(tab)) {
        activeTab = tab;
        if (tab === 'versions') evolutionExpanded = true;
      }
    };
    if (window.location.hash) fromHash();
    window.addEventListener('hashchange', fromHash);
    return () => window.removeEventListener('hashchange', fromHash);
  });
</script>

<Seo {locale} path={`/items/${item.hash}`} type="article" title={item.name} image={item.image || item.icon}
  description={[item.name, [item.tier, item.item_type].filter(Boolean).join(' '), locale === 'es' ? 'Destiny 2: definición del Manifest, ventajas, fuentes e historial de cambios.' : 'Destiny 2: Manifest definition, perks, sources and change history.'].filter(Boolean).join(' · ')} />

<main class="item-page">
  <div class="item-stage">
    <nav class="item-breadcrumb" aria-label={locale === 'es' ? 'Ruta de navegación' : 'Breadcrumb'}>
      <a href={`/?lang=${locale}`}>{locale === 'es' ? 'Inicio' : 'Home'}</a><span>›</span>
      <a href={data.catalogReturn ?? `/items?lang=${locale}`}>{t.items}</a><span>›</span><span>{item.name}</span>
    </nav>

    {#if item.image}<div class="item-hero-art"><img src={item.image} alt={item.name} /></div>{/if}
    <span class="item-hero-capture">DESTINY 2 / {item.hash} · {t.capture} {item.manifest_capture_id}</span>
    <section class="item-hero" class:without-art={!item.image} aria-labelledby="item-title">
      <div class="item-hero-copy">
        {#if item.is_current === false}<p class="item-retired">{t.retired}</p>{/if}
        <div class="item-title-row">
          {#if item.icon}<img class="item-icon" src={item.icon} alt="" />{/if}
          <div><h1 id="item-title">{item.name}</h1><p class="item-type">{[item.tier, item.item_type].filter(Boolean).join(' · ') || t.identity}</p></div>
        </div>
        {#if item.flavor_text}<p class="item-flavor">{item.flavor_text}</p>{/if}
        {#if item.description}<p class="item-description">{item.description}</p>{/if}
        <div class="item-tags">
        {#if item.traits?.ammo_type >= 1 && item.traits.ammo_type <= 3}
          <div class="item-tag item-tag-ammo" data-ammo={item.traits.ammo_type}>
            <!-- Ammo silhouette follows Destiny's one, two and three round symbols. -->
            <svg viewBox="0 0 1434 1024" aria-hidden="true">
              <path d="M179.2 1024 0 844.8V179.2L179.2 0h1075.2L1433.6 179.2v665.6L1254.4 1024Zm51.2-128h972.8l102.4-102.4V230.4L1203.2 128H230.4L128 230.4v563.2Z" />
              {#each Array.from({ length: item.traits.ammo_type }, (_, index) => 716.8 + (index - (item.traits.ammo_type - 1) / 2) * 256) as center}
                <path d={`M${center} 243.2c38.4 0 89.6 128 89.6 179.2h-179.2c0-51.2 51.2-179.2 89.6-179.2zM${center - 89.6} 473.6h179.2v294.4h-179.2z`} />
              {/each}
            </svg>
            <span><strong>{t.ammo[item.traits.ammo_type]}</strong><small>{locale === 'es' ? 'Munición' : 'Ammo'}</small></span>
          </div>
        {/if}
        {#if item.traits?.damage && !item.traits.damage.unresolved}
          <div class="item-tag item-tag-damage">
            {#if item.traits.damage.icon}<img src={item.traits.damage.icon} alt="" />{/if}
            <span><strong>{item.traits.damage.name}</strong><small>{locale === 'es' ? 'Daño' : 'Damage'}</small></span>
          </div>
        {/if}
        {#if Number.isInteger(item.class_type) && item.class_type >= 0 && item.class_type <= 2}<div class="item-tag"><span><strong>{t.class[item.class_type]}</strong><small>{locale === 'es' ? 'Clase' : 'Class'}</small></span></div>{/if}
        {#if item.context?.energy_cost != null}<div class="item-tag"><span><strong>{item.context.energy_cost}</strong><small>{t.energy}</small></span></div>{/if}
        </div>
      </div>
    </section>
  </div>

  <nav class="item-section-nav" aria-label={locale === 'es' ? 'Secciones del objeto' : 'Item sections'}>
    {#each tabs as tab}<button type="button" id={`item-tab-${tab}`} aria-current={activeTab === tab ? 'page' : undefined} aria-controls={`item-panel-${tab}`} on:click={() => openTab(tab)}>{tabLabels[tab]}</button>{/each}
  </nav>

  <div class="item-content">
    <div role="region" id="item-panel-summary" aria-labelledby="item-tab-summary" hidden={activeTab !== 'summary'}>
      <ItemOverview {item} {locale} {openTab} />
    </div>

    {#if hasConfiguration}
      <div role="region" id="item-panel-perks" aria-labelledby="item-tab-perks" hidden={activeTab !== 'perks'}>
      <section id="configuration" class="item-panel" aria-labelledby="configuration-title">
        <div class="item-panel-heading"><div><p class="item-kicker">{t.configKicker}</p><h2 id="configuration-title">{t.configuration}</h2></div></div>
        {#if visiblePerks.length}
          <div class="item-perks">
            {#each visiblePerks as perk}<article class="item-perk"><div>{#if perk.icon}<img src={perk.icon} alt="" loading="lazy" />{/if}<h3>{perk.name}</h3></div>{#if perk.description}<p>{perk.description}</p>{/if}</article>{/each}
          </div>
        {/if}
        {#if hasInspectableSockets}
          <ItemPerkInspection {item} {locale} />
        {:else if item.sockets?.length}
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
      </div>
    {/if}

    {#if item.context?.lore}
      <div role="region" id="item-panel-lore" aria-labelledby="item-tab-lore" hidden={activeTab !== 'lore'}>
        <section id="lore" class="item-panel item-lore-panel" aria-labelledby="lore-title">
          <div class="item-panel-heading"><div><p class="item-kicker">DESTINY 2 / LORE</p><h2 id="lore-title">{t.lore}</h2></div></div>
          <div class="item-lore-body">{#each item.context.lore.split(/\n\s*\n/) as paragraph}<p>{paragraph}</p>{/each}</div>
        </section>
      </div>
    {/if}

    <div role="region" id="item-panel-versions" aria-labelledby="item-tab-versions" hidden={activeTab !== 'versions'}>
      <section id="evolution" class="item-panel" aria-labelledby="evolution-title">
        <div class="item-panel-heading"><div><p class="item-kicker">{t.historyKicker}</p><h2 id="evolution-title">{t.evolution}</h2></div></div>
        <ItemEvolution hash={item.hash} {locale} bind:expanded={evolutionExpanded} />
      </section>
      <RawItemJson hash={item.hash} capture={item.manifest_capture_id} {locale} index="02" bind:expanded={rawExpanded} />
    </div>

    <div role="region" id="item-panel-sources" aria-labelledby="item-tab-sources" hidden={activeTab !== 'sources'}>
      <ItemSources sources={item.sources ?? []} {locale} />
    </div>
  </div>
</main>
