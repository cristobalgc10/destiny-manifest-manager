<script>
  import '../app.css';
  import './home.css';
  import { page } from '$app/stores';
  import { browser } from '$app/environment';
  export let data;
  $: locale = data.locale;
  $: if (browser) document.documentElement.lang = locale;
  $: path = $page.url.pathname;
  $: labels = locale === 'es'
    ? { now: 'Ahora', activities: 'Actividades', vendors: 'Vendedores', calendar: 'Calendario', items: 'Objetos', changes: 'Cambios', search: 'Buscar actividad, arma, armadura…', language: 'Idioma', navigation: 'Navegación principal' }
    : { now: 'Now', activities: 'Activities', vendors: 'Vendors', calendar: 'Calendar', items: 'Items', changes: 'Changes', search: 'Search activity, weapon, armor…', language: 'Language', navigation: 'Main navigation' };

  function languageHref(lang, currentUrl) {
    const url = new URL(currentUrl);
    url.searchParams.set('lang', lang);
    return `${url.pathname}${url.search}`;
  }
</script>

<div class="site-shell">
  <header class="public-header">
    <a class="public-brand" href={`/?lang=${locale}`}><img src="/brand/universo-destiny-ivory-gold.png" alt="Universo Destiny" width="1306" height="326" /></a>
    <nav class="public-nav" aria-label={labels.navigation}>
      <a class:current={path === '/'} href={`/?lang=${locale}`}>{labels.now}</a>
      <a class:current={path.startsWith('/activities')} href={`/activities?lang=${locale}`}>{labels.activities}</a>
      <a class:current={path.startsWith('/vendors')} href={`/vendors?lang=${locale}`}>{labels.vendors}</a>
      <a class:current={path.startsWith('/calendar')} href={`/calendar?lang=${locale}`}>{labels.calendar}</a>
      <a class:current={path.startsWith('/items') || (path === '/search' && $page.url.searchParams.get('kind') === 'item')} href={`/items?lang=${locale}`}>{labels.items}</a>
      <a class:current={path.startsWith('/changes')} href={`/changes?lang=${locale}`}>{labels.changes}</a>
    </nav>
    <form action="/search" method="GET" role="search" class="public-header-search"><input type="hidden" name="lang" value={locale} /><span aria-hidden="true">⌕</span><input type="search" name="q" minlength="2" maxlength="120" placeholder={labels.search} aria-label={labels.search} /></form>
    <nav class="public-language" aria-label={labels.language}><a class:selected={locale === 'es'} href={languageHref('es', $page.url)}>ES</a><span>/</span><a class:selected={locale === 'en'} href={languageHref('en', $page.url)}>EN</a></nav>
  </header>
  <slot />
  <footer class="public-footer"><span>UNIVERSO DESTINY · © 2026</span><span>{locale === 'es' ? 'Datos observados y Bungie Manifest' : 'Observed data and Bungie Manifest'}</span><span>{locale === 'es' ? 'Proyecto independiente. No afiliado a Bungie.' : 'Independent project. Not affiliated with Bungie.'}</span><a href={`/developers?lang=${locale}`}>{locale === 'es' ? 'Desarrolladores' : 'Developers'}</a><a href="https://github.com/cristobalgc10/destiny-manifest-manager" rel="noopener">{locale === 'es' ? 'Código en GitHub' : 'Source on GitHub'}</a></footer>
</div>
