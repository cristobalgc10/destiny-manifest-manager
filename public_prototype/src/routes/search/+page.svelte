<script>
  import Seo from '$lib/Seo.svelte';
  import './search.css';
  export let data;
  $: locale = data.locale;
  $: results = data.result?.results ?? [];
  $: title = locale === 'es' ? 'Explorar el archivo' : 'Explore the archive';
  $: type = { item: locale === 'es' ? 'Objeto' : 'Item', activity: locale === 'es' ? 'Actividad' : 'Activity', vendor: locale === 'es' ? 'Vendedor' : 'Vendor' };
</script>

<Seo {locale} path="/search" {title} noindex={!!data.q}
  description={locale === 'es' ? 'Busca objetos, actividades y vendedores del Manifest publicado de Destiny 2.' : 'Find items, activities and vendors in the published Destiny 2 Manifest.'} />
<main class="public-search-page">
  <div class="page-eyebrow">MANIFEST / DESTINY 2</div>
  <h1>{title}</h1>
  <p>{locale === 'es' ? 'Busca objetos, actividades y vendedores del Manifest publicado.' : 'Find items, activities and vendors in the published Manifest.'}</p>
  <form action="/search" method="GET" role="search" class="public-search-form">
    <input type="hidden" name="lang" value={locale} />
    <label for="archive-query">{locale === 'es' ? 'Nombre o hash' : 'Name or hash'}</label>
    <div><input id="archive-query" type="search" name="q" value={data.q} minlength="2" maxlength="120" placeholder={locale === 'es' ? 'Buscar arma, actividad, vendedor…' : 'Search item, activity, vendor…'} /><button type="submit">{locale === 'es' ? 'Buscar' : 'Search'} ↗</button></div>
  </form>
  <nav class="search-kinds" aria-label={locale === 'es' ? 'Tipo de resultado' : 'Result type'}>
    {#each [['', locale === 'es' ? 'Todo' : 'All'], ['item', locale === 'es' ? 'Objetos' : 'Items'], ['activity', locale === 'es' ? 'Actividades' : 'Activities'], ['vendor', locale === 'es' ? 'Vendedores' : 'Vendors']] as [kind, label]}
      <a class:current={data.kind === kind} href={`/search?q=${encodeURIComponent(data.q)}&kind=${kind}&lang=${locale}`}>{label}</a>
    {/each}
  </nav>
  {#if data.q.length < 2}
    <p class="search-note">{locale === 'es' ? 'Escribe al menos dos caracteres.' : 'Enter at least two characters.'}</p>
  {:else if !data.result}
    <p class="search-note">{locale === 'es' ? 'La búsqueda no está disponible ahora.' : 'Search is unavailable right now.'}</p>
  {:else}
    <div class="search-results-head"><h2>{locale === 'es' ? 'Resultados' : 'Results'}</h2><span>{results.length} · MANIFEST #{data.result.capture_id}</span></div>
    {#each results as result (`${result.kind}-${result.hash}`)}
      <a class="search-result" href={`${result.url}?lang=${locale}`}>
        <span class="search-result-icon">{#if result.icon}<img src={result.icon} alt="" />{:else}✦{/if}</span>
        <span><small>{type[result.kind]}</small><strong>{result.name}</strong><em>#{result.hash}</em></span><b aria-hidden="true">↗</b>
      </a>
    {:else}<p class="search-note">{locale === 'es' ? 'Sin resultados. Prueba otro nombre o hash.' : 'No results. Try another name or hash.'}</p>{/each}
  {/if}
</main>
