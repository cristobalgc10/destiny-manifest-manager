<script>
  import { vendors, filterVendors } from '$lib/vendors.js';
  import { gameImage } from '$lib/catalog.js';
  import ItemSummary from '$lib/ItemSummary.svelte';

  export let data;

  let query = '';
  let selectedHash = vendors[0].hash;
  let selectedItemHash = vendors[0].possibleItems[0].hash;

  $: locale = data.locale;
  $: matches = filterVendors(locale, query);
  $: selected = matches.find((vendor) => vendor.hash === selectedHash) ?? matches[0];
  $: selectedItem = selected?.possibleItems.find((item) => item.hash === selectedItemHash) ?? selected?.possibleItems[0];

  const copy = {
    es: {
      title: 'Conoce a los vendedores', eyebrow: 'Directorio de vendedores',
      intro: 'Personajes y catálogos definidos en el Manifest. Su ubicación e inventario actuales aún no están verificados.',
      search: 'Buscar por nombre, función o destino', placeholder: 'Ej. Zavala o Última Ciudad',
      results: 'vendedores', select: 'Seleccionar vendedor', empty: 'No hay vendedores que coincidan con la búsqueda.', clear: 'Limpiar búsqueda',
      record: 'Ficha de vendedor', possiblePlace: 'Destino posible', noPlace: 'Sin destino en esta definición',
      currentPlace: 'Ubicación actual', unverified: 'Sin verificar',
      catalog: 'Catálogo definido', catalogCount: 'entradas posibles en el Manifest',
      preview: 'Muestra de objetos posibles', previewNote: 'Estos objetos figuran en la definición del vendedor. No son existencias actuales.',
      currentStock: 'Inventario actual', notCaptured: 'Aún no capturado',
      sampleItem: 'Objeto seleccionado', source: 'Captura 2 del Manifest · 13 idiomas',
      about: 'Sobre este vendedor',
      disclaimer: 'Las ubicaciones y artículos posibles no confirman disponibilidad, precio ni capacidad de compra.'
    },
    en: {
      title: 'Meet the vendors', eyebrow: 'Vendor directory',
      intro: 'Characters and catalogs defined in the Manifest. Their current location and inventory have not been verified yet.',
      search: 'Search by name, role or destination', placeholder: 'E.g. Zavala or Last City',
      results: 'vendors', select: 'Select vendor', empty: 'No vendors match this search.', clear: 'Clear search',
      record: 'Vendor record', possiblePlace: 'Possible destination', noPlace: 'No destination in this definition',
      currentPlace: 'Current location', unverified: 'Unverified',
      catalog: 'Defined catalog', catalogCount: 'possible Manifest entries',
      preview: 'Sample of possible items', previewNote: 'These items occur in the vendor definition. They are not current stock.',
      currentStock: 'Current inventory', notCaptured: 'Not captured yet',
      sampleItem: 'Selected item', source: 'Manifest capture 2 · 13 languages',
      about: 'About this vendor',
      disclaimer: 'Possible destinations and items do not confirm availability, price or purchase eligibility.'
    }
  };

  $: t = copy[locale];
</script>

<svelte:head>
  <title>{t.eyebrow} | Universo Destiny</title>
  <meta name="description" content={t.intro} />
</svelte:head>

<main class="vendors-page">
  <section class="vendor-workspace" aria-label={t.eyebrow}>
    <div class="section-heading"><div><p class="section-kicker">03 / {t.eyebrow}</p><h1 id="vendor-title">{t.title}</h1></div><span class="count">{String(matches.length).padStart(2, '0')} <small>/ {t.results}</small></span></div>
    <p class="vendor-page-intro">{t.intro}</p>
    <div class="vendor-search-wrap"><label class="search-field"><span>{t.search}</span><span class="search-control"><span aria-hidden="true">⌕</span><input type="search" bind:value={query} placeholder={t.placeholder} /></span></label><span class="vendor-source">{t.source}</span></div>

    <div class="vendor-grid">
      <div class="vendor-list" aria-label={t.results}>
        {#each matches as vendor, index (vendor.hash)}
          <button class:chosen={selected?.hash === vendor.hash} type="button" class="vendor-card" on:click={() => selectedHash = vendor.hash} aria-label={`${t.select}: ${vendor.name[locale]}`} aria-pressed={selected?.hash === vendor.hash}>
            <span class="vendor-card-image"><img src={gameImage(vendor.portrait)} alt="" loading="lazy" /></span>
            <span class="vendor-card-content"><small>{String(index + 1).padStart(2, '0')} / {vendor.hash}</small><strong>{vendor.name[locale]}</strong><span>{vendor.subtitle[locale]}</span></span>
            <span class="vendor-card-arrow" aria-hidden="true">↗</span>
          </button>
        {:else}
          <div class="empty-state"><span aria-hidden="true">∅</span><p>{t.empty}</p><button type="button" on:click={() => query = ''}>{t.clear}</button></div>
        {/each}
      </div>

      {#if selected}
        <article class="vendor-detail" aria-label={t.record}>
          <div class="vendor-banner">
            {#if gameImage(selected.background)}<img class="vendor-banner-bg" src={gameImage(selected.background)} alt="" />{:else}<img class="vendor-banner-fallback" src={gameImage(selected.portrait)} alt="" />{/if}
            <span class="vendor-banner-code">VENDOR / {selected.hash}</span>
            <div class="vendor-banner-identity"><p class="section-kicker">{t.record}</p><h2>{selected.name[locale]}</h2><p>{selected.subtitle[locale]}</p></div>
            <div class="vendor-banner-location"><span>{t.possiblePlace}</span><strong>{selected.possibleDestinations.length ? selected.possibleDestinations.map((place) => place[locale]).join(' · ') : t.noPlace}</strong><small>{t.currentPlace}: {t.unverified}</small></div>
          </div>
          <div class="vendor-detail-body">
            <section class="vendor-inventory" aria-label={t.preview}>
              <div class="inventory-heading"><div><p class="section-kicker">{t.catalog}</p><h3>{t.preview}</h3></div><span>{String(selected.possibleItems.length).padStart(2, '0')} / {String(selected.catalogCount).padStart(2, '0')}<small>{t.catalogCount}</small></span></div>
              <div class="inventory-state"><strong>○ {t.currentStock}: {t.notCaptured}</strong><span>{t.previewNote}</span></div>
              <div class="vendor-items">
                {#each selected.possibleItems as item (item.hash)}
                  <button type="button" class:chosen={selectedItem?.hash === item.hash} aria-label={`${t.sampleItem}: ${item.name[locale]}`} aria-pressed={selectedItem?.hash === item.hash} on:click={() => selectedItemHash = item.hash}>
                    <img src={gameImage(item.icon)} alt="" loading="lazy" /><span>{item.name[locale]}</span>
                  </button>
                {/each}
              </div>
              {#if selectedItem}<div class="vendor-selected-item"><ItemSummary item={selectedItem} {locale} label={t.sampleItem} /></div>{/if}
            </section>
            <div class="vendor-about"><p class="section-kicker">{t.about}</p><p>{selected.description[locale]}</p><small>{t.source} · {t.disclaimer}</small></div>
          </div>
        </article>
      {/if}
    </div>
  </section>
</main>
