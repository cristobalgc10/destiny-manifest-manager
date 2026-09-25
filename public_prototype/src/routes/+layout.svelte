<script>
  import '../app.css';
  import { page } from '$app/stores';

  export let data;

  $: locale = data.locale;
  $: path = $page.url.pathname;
  $: labels = locale === 'es'
    ? { archive: 'Archivo independiente de Destiny 2', home: 'Inicio', activities: 'Actividades', items: 'Objetos', vendors: 'Vendedores', language: 'Idioma', main: 'Principal', sample: 'Muestra de objeto', prototype: 'Prototipo público', source: 'Datos observados y Bungie Manifest', legal: 'Proyecto independiente. No afiliado a Bungie.' }
    : { archive: 'Independent Destiny 2 archive', home: 'Home', activities: 'Activities', items: 'Items', vendors: 'Vendors', language: 'Language', main: 'Main', sample: 'Item sample', prototype: 'Public prototype', source: 'Observed data and Bungie Manifest', legal: 'Independent project. Not affiliated with Bungie.' };
</script>

<div class="site-shell">
  <header class="masthead">
    <a class="brand" href={`/?lang=${locale}`}>
      <img src="/brand/universo-destiny-ivory-gold.png" alt="Universo Destiny" width="1306" height="326" />
    </a>
    <span class="archive-label">{labels.archive}</span>
    <nav class="language" aria-label={labels.language}>
      <a href="?lang=es" data-sveltekit-reload aria-current={locale === 'es' ? 'page' : undefined}>ES</a>
      <span aria-hidden="true">/</span>
      <a href="?lang=en" data-sveltekit-reload aria-current={locale === 'en' ? 'page' : undefined}>EN</a>
    </nav>
  </header>

  <nav class="primary-nav" aria-label={labels.main}>
    <a class:active-tab={path === '/'} href={`/?lang=${locale}`} aria-current={path === '/' ? 'page' : undefined}>01 <strong>{labels.home}</strong></a>
    <a class:active-tab={path.startsWith('/activities')} href={`/activities?lang=${locale}`} aria-current={path.startsWith('/activities') ? 'page' : undefined}>02 <strong>{labels.activities}</strong></a>
    <a class:active-tab={path.startsWith('/vendors')} href={`/vendors?lang=${locale}`} aria-current={path.startsWith('/vendors') ? 'page' : undefined}>03 <strong>{labels.vendors}</strong></a>
    <a class:active-tab={path.startsWith('/items')} href={`/items/253843484?lang=${locale}`} aria-current={path.startsWith('/items') ? 'page' : undefined} title={labels.sample}>04 <strong>{labels.items}</strong></a>
    <span class="nav-end">{labels.prototype} / 01</span>
  </nav>

  <slot />

  <footer><span>UNIVERSO DESTINY / © 2026</span><span>{labels.source}</span><span>{labels.legal}</span></footer>
</div>
