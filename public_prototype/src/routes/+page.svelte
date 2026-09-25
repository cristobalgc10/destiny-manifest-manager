<script>
  import { activities, sampleItem, filterActivities, gameImage } from '$lib/catalog.js';
  import ItemSummary from '$lib/ItemSummary.svelte';

  export let data;

  let query = '';
  let imageOnly = false;
  let selectedHash = activities[1].hash;

  $: locale = data.locale;
  $: matches = filterActivities(locale, query, imageOnly);
  $: selected = matches.find((activity) => activity.hash === selectedHash) ?? matches[0];

  const copy = {
    es: {
      archive: 'Archivo independiente de Destiny 2',
      activities: 'Actividades',
      collections: 'Colecciones',
      vendors: 'Vendedores',
      soon: 'Futuro',
      prototype: 'Prototipo visual / 01',
      eyebrow: 'Directorio de actividades',
      title: 'Explora el universo',
      intro: 'Consulta definiciones del Manifest con su lugar e imagen originales. El estado de juego en vivo aún no forma parte de estos datos.',
      search: 'Buscar por actividad o lugar',
      searchPlaceholder: 'Ej. Ciudad Onírica',
      imageOnly: 'Solo con imagen',
      results: 'definiciones',
      select: 'Seleccionar actividad',
      noImage: 'Sin imagen de actividad',
      empty: 'No hay actividades que coincidan con estos filtros.',
      clear: 'Limpiar filtros',
      detail: 'Detalle de actividad',
      location: 'Lugar',
      availability: 'Disponibilidad actual',
      unverified: 'Sin verificar',
      rewards: 'Recompensas actuales',
      notRecorded: 'No registradas',
      definition: 'Definición del Manifest',
      capture: 'Captura 2 · 13 idiomas',
      catalog: 'Muestra de objeto',
      unrelated: 'Ejemplo independiente; no es recompensa de estas actividades',
      item: 'Ficha de objeto',
      compact: 'Vista compacta para listados',
      compactLabel: 'Objeto · ficha reducida',
      weaponPage: 'Explorar página de arma: Chaquetero',
      source: 'Imágenes y nombres: Bungie Manifest',
      legal: 'Proyecto independiente. No afiliado a Bungie.'
    },
    en: {
      archive: 'Independent Destiny 2 archive',
      activities: 'Activities',
      collections: 'Collections',
      vendors: 'Vendors',
      soon: 'Planned',
      prototype: 'Visual prototype / 01',
      eyebrow: 'Activity directory',
      title: 'Explore the universe',
      intro: 'Browse Manifest definitions with their original location and image. Live game status is not part of this data yet.',
      search: 'Search activity or location',
      searchPlaceholder: 'E.g. Dreaming City',
      imageOnly: 'With image only',
      results: 'definitions',
      select: 'Select activity',
      noImage: 'No activity image',
      empty: 'No activities match these filters.',
      clear: 'Clear filters',
      detail: 'Activity detail',
      location: 'Location',
      availability: 'Current availability',
      unverified: 'Unverified',
      rewards: 'Current rewards',
      notRecorded: 'Not recorded',
      definition: 'Manifest definition',
      capture: 'Capture 2 · 13 languages',
      catalog: 'Item sample',
      unrelated: 'Separate example; not a reward from these activities',
      item: 'Item record',
      compact: 'Compact view for lists',
      compactLabel: 'Item · compact record',
      weaponPage: 'Explore weapon page: Turncoat',
      source: 'Images and names: Bungie Manifest',
      legal: 'Independent project. Not affiliated with Bungie.'
    }
  };

  $: t = copy[locale];

  function clearFilters() {
    query = '';
    imageOnly = false;
  }
</script>

<svelte:head>
  <title>{t.activities} | Universo Destiny</title>
  <meta name="description" content={t.intro} />
</svelte:head>

<main>
    <section class="hero" aria-labelledby="hero-title">
      <div class="hero-image" aria-hidden="true"></div>
      <div class="hero-content">
        <p class="eyebrow"><span class="rule"></span>{t.eyebrow} <span class="hero-count">/ 001</span></p>
        <h1 id="hero-title">{t.title}</h1>
        <p>{t.intro}</p>
      </div>
      <div class="hero-side" aria-hidden="true">UD / ARCHIVE<br />002 · 026</div>
    </section>

    <section class="workspace" aria-label={t.activities}>
      <div class="section-heading">
        <div><p class="section-kicker">01 / {t.eyebrow}</p><h2>{t.activities}</h2></div>
        <span class="count">{String(matches.length).padStart(2, '0')} <small>/ {t.results}</small></span>
      </div>

      <div class="filters">
        <label class="search-field">
          <span>{t.search}</span>
          <span class="search-control"><span aria-hidden="true">⌕</span><input type="search" bind:value={query} placeholder={t.searchPlaceholder} /></span>
        </label>
        <label class="image-filter"><input type="checkbox" bind:checked={imageOnly} /><span class="check-art" aria-hidden="true"></span>{t.imageOnly}</label>
      </div>

      <div class="directory">
        <div class="activity-list" aria-label={t.activities}>
          {#each matches as activity (activity.hash)}
            <button class:selected={selected?.hash === activity.hash} class="activity-row" type="button" on:click={() => selectedHash = activity.hash} aria-label={`${t.select}: ${activity.name[locale]}`} aria-pressed={selected?.hash === activity.hash}>
              <span class="row-image">
                {#if gameImage(activity.image)}<img src={gameImage(activity.image)} alt="" loading="lazy" />{:else}<span class="image-fallback" aria-hidden="true">UD <small>///</small></span>{/if}
              </span>
              <span class="row-content"><span class="row-index">{String(activities.indexOf(activity) + 1).padStart(2, '0')} / GAMBIT</span><strong>{activity.name[locale]}</strong><small>{activity.location[locale]}</small></span>
              <span class="row-arrow" aria-hidden="true">↗</span>
            </button>
          {:else}
            <div class="empty-state"><span aria-hidden="true">∅</span><p>{t.empty}</p><button type="button" on:click={clearFilters}>{t.clear}</button></div>
          {/each}
        </div>

        <aside class="detail" aria-label={t.detail}>
          {#if selected}
            <div class="detail-image">
              {#if gameImage(selected.image)}<img src={gameImage(selected.image)} alt="" />{:else}<div class="detail-fallback">{t.noImage}</div>{/if}
              <span class="image-corner">UD / {String(activities.indexOf(selected) + 1).padStart(3, '0')}</span>
            </div>
            <div class="detail-body">
              <p class="section-kicker">{t.detail} <span>/ {selected.hash}</span></p>
              <h3>{selected.name[locale]}</h3>
              <p class="detail-description">{selected.description[locale]}</p>
              <dl>
                <div><dt>{t.location}</dt><dd>{selected.location[locale]}</dd></div>
                <div><dt>{t.availability}</dt><dd class="unknown"><span aria-hidden="true">○</span> {t.unverified}</dd></div>
                <div><dt>{t.rewards}</dt><dd class="unknown">{t.notRecorded}</dd></div>
                <div><dt>{t.definition}</dt><dd>{t.capture}</dd></div>
              </dl>
            </div>
          {:else}
            <div class="detail-empty">{t.empty}</div>
          {/if}
        </aside>
      </div>
    </section>

    <section class="object-sample" aria-labelledby="item-title">
      <div class="section-heading"><div><p class="section-kicker">02 / {t.catalog}</p><h2 id="item-title">{t.item}</h2></div><span class="sample-tag">COMPONENT / 01</span></div>
      <p class="sample-disclaimer">{t.unrelated}</p>
      <div class="item-showcase">
        <div class="item-icon"><img src={gameImage(sampleItem.icon)} alt="" /><span class="item-corner" aria-hidden="true">✦</span></div>
        <div class="item-info"><p class="section-kicker">DESTINY INVENTORY ITEM / {sampleItem.hash}</p><h3>{sampleItem.name[locale]}</h3><p>{sampleItem.type[locale]}</p></div>
        <img class="item-screen" src={gameImage(sampleItem.screenshot)} alt="" loading="lazy" />
      </div>
      <div class="compact-example">
        <p class="section-kicker">{t.compact}</p>
        <ItemSummary item={sampleItem} {locale} label={t.compactLabel} subtitle={sampleItem.type[locale]} />
      </div>
      <a class="item-page-link" href={`/items/253843484?lang=${locale}`}>{t.weaponPage} <span aria-hidden="true">↗</span></a>
    </section>
</main>
