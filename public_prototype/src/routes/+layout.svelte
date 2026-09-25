<script>
  import '../app.css';
  import { page } from '$app/stores';

  export let data;

  $: locale = data.locale;
  $: path = $page.url.pathname;
  $: labels = locale === 'es'
    ? { archive: 'Archivo independiente de Destiny 2', activities: 'Actividades', collections: 'Colecciones', vendors: 'Vendedores', language: 'Idioma', main: 'Principal', sample: 'Muestra de componente', prototype: 'Prototipo visual', source: 'Imágenes y nombres: Bungie Manifest', legal: 'Proyecto independiente. No afiliado a Bungie.' }
    : { archive: 'Independent Destiny 2 archive', activities: 'Activities', collections: 'Collections', vendors: 'Vendors', language: 'Language', main: 'Main', sample: 'Component sample', prototype: 'Visual prototype', source: 'Images and names: Bungie Manifest', legal: 'Independent project. Not affiliated with Bungie.' };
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
    <a class:active-tab={path === '/'} href={`/?lang=${locale}`} aria-current={path === '/' ? 'page' : undefined}>01 <strong>{labels.activities}</strong></a>
    <a href={`/?lang=${locale}#item-title`} title={labels.sample}>02 <strong>{labels.collections}</strong> <small>↘</small></a>
    <a class:active-tab={path === '/vendors'} href={`/vendors?lang=${locale}`} aria-current={path === '/vendors' ? 'page' : undefined}>03 <strong>{labels.vendors}</strong></a>
    <span class="nav-end">{labels.prototype} / 01</span>
  </nav>

  <slot />

  <footer><span>UNIVERSO DESTINY / © 2026</span><span>{labels.source}</span><span>{labels.legal}</span></footer>
</div>
