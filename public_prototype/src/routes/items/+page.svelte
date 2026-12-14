<script>
  import Seo from '$lib/Seo.svelte';
  import './arsenal.css';
  import { onMount } from 'svelte';
  import { navigating } from '$app/stores';
  import { catalogAttribute, catalogHref, catalogItemHref, catalogOptions } from '$lib/item-catalog.js';
  export let data;
  let filtersOpen = true;
  onMount(() => {
    filtersOpen = !window.matchMedia('(max-width: 700px)').matches;
  });
  $: locale = data.locale;
  $: es = locale === 'es';
  $: filters = data.filters;
  $: armor = filters.kind === 'armor';
  $: options = catalogOptions(locale, filters.kind);
  $: catalog = data.catalog;
  $: active = ['subtype', 'tier', 'damage', 'class', 'slot'].filter((key) => filters[key]);
  $: labels = es
    ? { subtype: armor ? 'Pieza' : 'Tipo de arma', tier: 'Rareza', damage: 'Daño', class: 'Clase', slot: 'Ranura', sort: 'Ordenar por' }
    : { subtype: armor ? 'Piece' : 'Weapon type', tier: 'Rarity', damage: 'Damage', class: 'Class', slot: 'Slot', sort: 'Sort by' };
  $: filterFields = ['subtype', 'tier', armor ? 'class' : 'damage', 'slot', 'sort'];
  $: pageCount = catalog ? Math.ceil(catalog.total / catalog.page_size) : 0;
</script>

<Seo {locale} path="/items" query={{ kind: armor ? 'armor' : '', page: filters.page === '1' ? '' : filters.page }}
  title={es ? 'El arsenal: armas y armaduras' : 'The arsenal: weapons and armor'}
  description={es ? 'Explora armas y armaduras de Destiny 2. Filtra por tipo, rareza, daño o clase y descubre sus ventajas y fuentes.' : 'Explore Destiny 2 weapons and armor. Filter by type, rarity, damage or class and inspect perks and sources.'} />
<svelte:head><link rel="preconnect" href="https://www.bungie.net" /></svelte:head>

<main class="arsenal" aria-busy={Boolean($navigating)}>
  <a class="arsenal-skip" href="#arsenal-results">{es ? 'Saltar a los resultados' : 'Skip to results'}</a>
  <header class="arsenal-intro">
    <div>
      <h1>{es ? 'El arsenal' : 'The arsenal'}<span aria-hidden="true">.</span></h1>
      <p>{es ? 'Encuentra tu próxima pieza.' : 'Find your next piece.'} <span>{es ? 'Explora las armas y armaduras de Destiny 2.' : 'Explore Destiny 2 weapons and armor.'}</span></p>
    </div>
    <a class="arsenal-archive-link" href={`/search?lang=${locale}`}>{es ? 'Buscar en todo el archivo' : 'Search the full archive'} <span aria-hidden="true">↗</span></a>
  </header>

  <nav class="arsenal-tabs" aria-label={es ? 'Tipo de equipamiento' : 'Equipment kind'}>
    <a class:chosen={!armor} aria-current={!armor ? 'page' : undefined} href={catalogHref(filters, locale, { kind: 'weapons' })}><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M4 12h19l5 4v4H16l-4 7H7l3-7H4zM7 8h12v4M22 12V8h5" /></svg>{es ? 'Armas' : 'Weapons'}</a>
    <a class:chosen={armor} aria-current={armor ? 'page' : undefined} href={catalogHref(filters, locale, { kind: 'armor' })}><svg viewBox="0 0 32 32" aria-hidden="true"><path d="m10 5 6 3 6-3 7 7-5 5-3-2v12H11V15l-3 2-5-5z" /></svg>{es ? 'Armaduras' : 'Armor'}</a>
    <span class="arsenal-manifest">{es ? 'Catálogo del Manifest' : 'Manifest catalog'}</span>
  </nav>

  <form class="arsenal-form" action="/items" method="GET" role="search">
    <input type="hidden" name="lang" value={locale} /><input type="hidden" name="kind" value={filters.kind} />
    <div class="arsenal-search">
      <label for="arsenal-query">{es ? 'Nombre o hash' : 'Name or hash'}</label>
      <div><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="m16 16 5 5" /></svg><input id="arsenal-query" type="search" name="q" autocomplete="off" maxlength="120" value={filters.q} placeholder={es ? (armor ? 'Busca una armadura…' : 'Busca un arma…') : (armor ? 'Search armor…' : 'Search weapons…')} /><button type="submit">{es ? 'Buscar' : 'Search'} <span aria-hidden="true">↗</span></button></div>
    </div>
    <details class="arsenal-filter-panel" open={filtersOpen}>
      <summary>{es ? 'Filtros y orden' : 'Filters and order'} {#if active.length}<span>{active.length}</span>{/if}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg></summary>
      <div class="arsenal-filter-fields">
        {#each filterFields as key}
          <label for={`filter-${key}`}>{labels[key]}<select id={`filter-${key}`} name={key} value={filters[key] ?? ''}>{#if key !== 'sort'}<option value="">{es ? 'Cualquiera' : 'Any'}</option>{/if}{#each options[key] as option}<option value={option.value}>{option.label}</option>{/each}</select></label>
        {/each}
        <button class="arsenal-apply" type="submit">{es ? 'Aplicar filtros' : 'Apply filters'} <span aria-hidden="true">↗</span></button>
      </div>
    </details>
  </form>

  <div class="arsenal-results-bar" id="arsenal-results" tabindex="-1" aria-live="polite" aria-atomic="true">
    <div>
      {#if $navigating}<p>{es ? 'Actualizando el arsenal…' : 'Updating the arsenal…'}</p>
      {:else if catalog}<h2><strong>{catalog.total.toLocaleString(es ? 'es-ES' : 'en-GB')}</strong> {es ? (armor ? 'armaduras' : 'armas') : (armor ? 'armor pieces' : 'weapons')}</h2>
      {:else}<h2>{es ? 'Equipamiento' : 'Equipment'}</h2>{/if}
      {#if catalog?.capture_id}<span>Manifest #{catalog.capture_id}</span>{/if}
    </div>
    {#if filters.q || active.length}<a class="arsenal-clear" href={catalogHref({ kind: filters.kind }, locale)}>{es ? 'Limpiar búsqueda y filtros' : 'Clear search and filters'} <span aria-hidden="true">×</span></a>{/if}
  </div>

  {#if active.length || filters.q}
    <nav class="arsenal-active-filters" aria-label={es ? 'Filtros aplicados' : 'Applied filters'}>
      {#if filters.q}<a href={catalogHref(filters, locale, { q: '' })} aria-label={`${es ? 'Quitar búsqueda' : 'Remove search'}: ${filters.q}`}>“{filters.q}” <span aria-hidden="true">×</span></a>{/if}
      {#each active as key}
        <a href={catalogHref(filters, locale, { [key]: '' })} aria-label={`${es ? 'Quitar' : 'Remove'} ${labels[key]}: ${catalogAttribute(options, key, filters[key])}`}>{catalogAttribute(options, key, filters[key]) || filters[key]} <span aria-hidden="true">×</span></a>
      {/each}
    </nav>
  {/if}

  {#if !catalog}
    <section class="arsenal-empty"><h2>{es ? 'El arsenal no está disponible' : 'The arsenal is unavailable'}</h2><p>{es ? 'No hemos podido cargar el catálogo. Vuelve a intentarlo en unos instantes.' : 'We could not load the catalog. Please try again in a moment.'}</p><a href={catalogHref(filters, locale)}>{es ? 'Volver a intentar' : 'Try again'} ↗</a></section>
  {:else if !catalog.results.length}
    <section class="arsenal-empty"><h2>{es ? 'No hay coincidencias' : 'No matches'}</h2><p>{es ? 'Prueba con menos filtros o con otro nombre. También puedes buscar por hash.' : 'Try fewer filters or another name. You can also search by hash.'}</p><a href={catalogHref({ kind: filters.kind }, locale)}>{es ? 'Ver todo el equipamiento' : 'View all equipment'} ↗</a></section>
  {:else}
    <div class="arsenal-grid">
      {#each catalog.results as item, index}
        <a class="arsenal-card" class:exotic={item.tier === 6} href={catalogItemHref(item.hash, filters, locale)}>
          <div class="arsenal-card-art">
            {#if item.icon}<img class="arsenal-card-fallback" src={item.icon} alt="" loading="lazy" width="96" height="96" />{/if}
            {#if item.image}<img class="arsenal-card-screen" src={item.image} alt="" loading={index < 4 ? 'eager' : 'lazy'} fetchpriority={index === 0 ? 'high' : 'auto'} width="480" height="300" />{/if}
            <span class="arsenal-card-tier">{catalogAttribute(options, 'tier', item.tier) || item.tier_name}</span>
          </div>
          <div class="arsenal-card-body">
            <div class="arsenal-card-identity">
              {#if item.icon}<img src={item.icon} alt="" loading="lazy" width="44" height="44" />{/if}<div><p>{item.type_name || catalogAttribute(options, 'subtype', item.subtype)}</p><h3>{item.name}</h3></div>
            </div>
            <div class="arsenal-card-attributes">
              {#if !armor && catalogAttribute(options, 'damage', item.damage_type)}<span class={`damage damage-${item.damage_type}`}><i aria-hidden="true"></i>{catalogAttribute(options, 'damage', item.damage_type)}</span>
              {:else if armor && catalogAttribute(options, 'class', item.class_type)}<span>{catalogAttribute(options, 'class', item.class_type)}</span>{/if}
              <span>{catalogAttribute(options, 'slot', item.slot)}</span>
              <span class="arsenal-card-arrow" aria-hidden="true">↗</span>
            </div>
            <span class="arsenal-card-reference">#{item.hash}</span>
          </div>
        </a>
      {/each}
    </div>
    <nav class="arsenal-pagination" aria-label={es ? 'Páginas del arsenal' : 'Arsenal pages'}>
      {#if catalog.page > 1}<a href={catalogHref(filters, locale, { page: String(catalog.page - 1) })} rel="prev">← {es ? 'Anterior' : 'Previous'}</a>{:else}<span></span>{/if}
      <span>{es ? 'Página' : 'Page'} <strong>{catalog.page}</strong> {es ? 'de' : 'of'} {pageCount}</span>
      {#if catalog.page < pageCount}<a href={catalogHref(filters, locale, { page: String(catalog.page + 1) })} rel="next">{es ? 'Siguiente' : 'Next'} →</a>{:else}<span></span>{/if}
    </nav>
  {/if}
  <p class="arsenal-provenance">{es ? 'El Manifest describe el equipamiento; no confirma que pueda obtenerse ahora. Las variantes con distinto hash aparecen por separado. Consulta las fuentes y el historial en cada ficha.' : 'The Manifest describes equipment; it does not confirm current availability. Variants with different hashes appear separately. Check sources and history on each item page.'}</p>
</main>
