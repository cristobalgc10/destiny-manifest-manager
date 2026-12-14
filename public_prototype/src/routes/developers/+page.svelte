<script>
  import Seo from '$lib/Seo.svelte';
  import { env } from '$env/dynamic/public';
  import { apiBase, REPOSITORY } from '$lib/developers.js';
  import '../search/search.css';
  import './developers.css';
  export let data;
  $: locale = data.locale;
  $: es = locale === 'es';
  $: base = apiBase(env.PUBLIC_SITE_ORIGIN);
  $: suffix = es ? '' : '?lang=en';
  $: endpoints = data.endpoints;
</script>

<Seo {locale} path="/developers" title={es ? 'Desarrolladores' : 'Developers'}
  description={es ? 'API pública de solo lectura, especificación OpenAPI, datos abiertos descargables y feeds Atom de Universo Destiny.' : 'Universo Destiny read-only public API, OpenAPI specification, downloadable open data and Atom feeds.'} />
<main class="public-search-page developers-page">
  <p class="page-eyebrow">API / OPEN DATA</p>
  <h1>{es ? 'Desarrolladores' : 'Developers'}</h1>
  <p>{es
    ? 'Universo Destiny ofrece una API pública, anónima y de solo lectura con el archivo del Manifest de Destiny 2 (todas las versiones, en español e inglés) y las observaciones diarias de vendedores y actividades tras cada reinicio. Admite peticiones desde navegadores de cualquier origen (CORS, solo GET).'
    : 'Universo Destiny offers a public, anonymous, read-only API with the Destiny 2 Manifest archive (every version, in Spanish and English) and the daily observations of vendors and activities after each reset. Browsers can call it from any origin (CORS, GET only).'}</p>

  <h2>{es ? 'URL base' : 'Base URL'}</h2>
  <p><code>{base}</code> · {es ? 'parámetro' : 'parameter'} <code>lang=es|en</code> ({es ? 'por defecto' : 'default'} <code>es</code>).</p>

  <h2>{es ? 'Ejemplos' : 'Examples'}</h2>
  <pre><code>{`# ${es ? 'Qué ha cambiado en las últimas actualizaciones' : 'What changed in the latest updates'}
curl -H "User-Agent: my-app/1.0 (contact@example.org)" "${base}changes/"

# ${es ? 'Inventario observado de Xûr' : 'Observed Xûr inventory'}
curl -H "User-Agent: my-app/1.0 (contact@example.org)" "${base}vendors/2190858386/?lang=en"

# ${es ? 'Buscar un objeto' : 'Search for an item'}
curl -G -H "User-Agent: my-app/1.0 (contact@example.org)" --data-urlencode "q=Gjallarhorn" "${base}search/"`}</code></pre>

  <h2>{es ? 'Referencia' : 'Reference'}</h2>
  <p>{es ? 'La especificación OpenAPI 3.1 es la referencia completa de parámetros, límites y respuestas:' : 'The OpenAPI 3.1 specification is the complete reference for parameters, limits and responses:'}
    <a href={`${base}openapi.json`}>openapi.json</a>{#if data.specVersion} (v{data.specVersion}){/if}.</p>
  {#if endpoints}
    <table class="developers-table">
      <thead><tr><th>GET</th><th>{es ? 'Descripción' : 'Description'}</th><th>{es ? 'Parámetros' : 'Parameters'}</th></tr></thead>
      <tbody>
        {#each endpoints as endpoint (endpoint.path)}
          <tr><td><code>{endpoint.path}</code></td><td>{endpoint.summary}</td>
            <td>{endpoint.parameters.map((parameter) => `${parameter.name}${parameter.required ? '*' : ''}`).join(', ')}</td></tr>
        {/each}
      </tbody>
    </table>
    <p><small>* {es ? 'obligatorio' : 'required'}</small></p>
  {:else}
    <p class="developers-note">{es ? 'La lista de endpoints no está disponible ahora; consulta el documento OpenAPI.' : 'The endpoint list is unavailable right now; see the OpenAPI document.'}</p>
  {/if}

  <h2>{es ? 'Uso responsable' : 'Etiquette'}</h2>
  <ul>
    <li>{es ? 'Sé amable: no hay clave ni cuota, pero el servidor es pequeño. Evita ráfagas y consultas masivas en paralelo.' : 'Be gentle: there is no key or quota, but the server is small. Avoid bursts and large parallel crawls.'}</li>
    <li>{es ? 'Usa la caché: las respuestas llevan Cache-Control (60 s en la API, 1 h en datos abiertos y OpenAPI). Los datos del día cambian una vez tras el reinicio diario (17:00 UTC).' : 'Use the cache: responses carry Cache-Control (60 s for the API, 1 h for open data and OpenAPI). The daily data changes once after the daily reset (17:00 UTC).'}</li>
    <li>{es ? 'Identifícate con un User-Agent descriptivo (aplicación y contacto).' : 'Identify yourself with a descriptive User-Agent (application and contact).'}</li>
    <li>{es ? 'Para volcados completos usa los datos abiertos, no la API paginada. Ante un 503, espera y reintenta con espera creciente.' : 'For full dumps use the open data files instead of the paginated API. On a 503, wait and retry with backoff.'}</li>
  </ul>

  <h2>{es ? 'Datos abiertos' : 'Open data'}</h2>
  <p>{es ? 'Cada día se generan ficheros JSON comprimidos (gzip): el historial mensual de ofertas de vendedores y los cambios de cada actualización del Manifest, con suma SHA-256 en el índice.' : 'Gzip-compressed JSON files are generated daily: the monthly history of vendor offers and the changes of every Manifest update, with SHA-256 sums in the index.'}</p>
  <ul class="developers-links">
    <li><a href={`${base}exports/`}>{es ? 'Índice de datos abiertos' : 'Open data index'}</a></li>
  </ul>

  <h2>Feeds Atom</h2>
  <ul class="developers-links">
    <li><a href={`/feeds/changes.xml${suffix}`}>{es ? 'Actualizaciones del Manifest' : 'Manifest updates'}</a></li>
    <li><a href={`/feeds/xur.xml${suffix}`}>{es ? 'Xûr: ofertas por reinicio' : 'Xûr: offers per reset'}</a></li>
    <li><code>/feeds/vendors/&lt;hash&gt;.xml</code> · {es ? 'cualquier vendedor' : 'any vendor'}</li>
  </ul>

  <h2>{es ? 'Licencia y avisos' : 'License and notices'}</h2>
  <p>{es
    ? 'Destiny 2 y su contenido (nombres, iconos e imágenes) son © Bungie, Inc. Este proyecto es independiente y no está afiliado a Bungie. Los datos derivados (observaciones, historiales y cambios) se ofrecen tal cual, sin garantía de exactitud ni de disponibilidad. El código se publica bajo la licencia del repositorio.'
    : 'Destiny 2 and its content (names, icons and images) are © Bungie, Inc. This project is independent and not affiliated with Bungie. Derived data (observations, histories and changes) is offered as-is, with no warranty of accuracy or availability. The code is published under the repository license.'}</p>
  <p><a href={REPOSITORY} rel="noopener">{es ? 'Código fuente en GitHub' : 'Source code on GitHub'}</a></p>
</main>
