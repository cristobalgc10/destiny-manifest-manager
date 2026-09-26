<script>
  import { gameImage } from '$lib/catalog.js';
  import WeaponSimulator from '$lib/WeaponSimulator.svelte';
  import RawItemJson from '$lib/RawItemJson.svelte';
  import './item.css';

  export let data;

  let rawExpanded = false;

  $: item = data.item;
  $: locale = data.locale;
  $: detail = item.localized?.[locale] ?? { name: item.name, type: item.item_type, tier: item.tier };
  $: bars = (item.stats ?? []).filter((stat) => stat.scale === 'bar');
  $: extra = (item.stats ?? []).filter((stat) => stat.scale === 'number' && ![4284893193, 3871231066].includes(stat.hash));

  const copy = {
    es: {
      back: 'Volver a actividades', archive: 'Archivo de objetos', weapon: 'Arma / ficha de definición',
      identity: 'Identidad', frame: 'Definición del arma', active: 'Ventajas distintivas',
      activeNote: 'El funcionamiento descrito procede de las ventajas del Manifest.',
      performance: 'Rendimiento', baseStats: 'Estadísticas base', baseNote: 'Valores de la definición. Una copia concreta puede variar.',
      rpm: 'disparos/min', magazine: 'cargador', impact: 'impacto',
      configuration: 'Configuración', initial: 'Componentes iniciales', initialNote: 'Entradas iniciales de sockets; no representan tu copia ni todas las combinaciones posibles.',
      catalyst: 'Catalizador', catalystNote: 'Definido como opción de la ranura de catalizador. Progreso y posesión sin consultar.',
      context: 'Contexto', obtain: 'Fuente registrada', obtainNote: 'Fuente de la definición de coleccionable. Disponibilidad actual sin verificar.',
      lore: 'Historia del arma', readLore: 'Leer historia completa', rawJson: 'JSON del Manifest',
      provenance: 'Procedencia', provenanceText: 'Manifest de Bungie · captura 2 · definición estática',
      live: 'Sin datos de personaje, tiradas propias ni disponibilidad actual'
    },
    en: {
      back: 'Back to activities', archive: 'Item archive', weapon: 'Weapon / definition record',
      identity: 'Identity', frame: 'Weapon definition', active: 'Signature perks',
      activeNote: 'Perk behavior comes from Manifest definitions.',
      performance: 'Performance', baseStats: 'Base stats', baseNote: 'Definition values. A specific instance can differ.',
      rpm: 'rounds/min', magazine: 'magazine', impact: 'impact',
      configuration: 'Configuration', initial: 'Initial components', initialNote: 'Initial socket entries; neither your instance nor every possible combination.',
      catalyst: 'Catalyst', catalystNote: 'Defined as an option in the catalyst socket. Ownership and progress are not queried.',
      context: 'Context', obtain: 'Recorded source', obtainNote: 'Source in the collectible definition. Current availability is unverified.',
      lore: 'Weapon lore', readLore: 'Read full lore', rawJson: 'Manifest JSON',
      provenance: 'Provenance', provenanceText: 'Bungie Manifest · capture 2 · static definition',
      live: 'No character data, personal rolls or current availability'
    }
  };

  $: t = copy[locale];
</script>

<svelte:head>
  <title>{detail.name} | Universo Destiny</title>
  <meta name="description" content={`${detail.name} · ${detail.type} · ${item.modSlots ? (locale === 'es' ? 'Vista previa de componentes y estadísticas' : 'Component and stat preview') : `${t.baseStats} · ${t.active}`}`} />
</svelte:head>

{#if data.generic}
  <main class="generic-item-page">
    <a href={`/search?kind=item&lang=${locale}`}>← {locale === 'es' ? 'Objetos' : 'Items'}</a>
    <section class="generic-item-hero" style:background-image={item.image ? `linear-gradient(90deg, #08171b 12%, #08171b99 65%), url('${item.image}')` : ''}>
      <p class="section-kicker">MANIFEST / #{item.manifest_capture_id}</p>
      <div class="generic-item-title">{#if item.icon}<img src={item.icon} alt="" />{/if}<div><span>{item.tier} · {item.item_type}</span><h1>{item.name}</h1></div></div>
      <p>{item.description}</p>
    </section>
    <section class="generic-item-offers"><p class="section-kicker">{locale === 'es' ? 'DISPONIBILIDAD OBSERVADA' : 'OBSERVED AVAILABILITY'}</p>
      {#if item.offers?.length}
        {#each item.offers as offer}<a href={`/vendors/${offer.vendor_hash}?lang=${locale}`}>{offer.vendor_name} · {offer.scope === 'account' ? (locale === 'es' ? 'cuenta vinculada' : 'linked account') : (locale === 'es' ? 'fuente pública' : 'public source')} ↗</a>{/each}
      {:else}<p>{locale === 'es' ? 'Disponibilidad no comprobada' : 'Availability unverified'}</p>{/if}
    </section>
  </main>
{:else if item.modSlots}
  <WeaponSimulator {item} {locale} />
{:else}
<main class="weapon-page">
  <div class="weapon-breadcrumb">
    <a href={`/?lang=${locale}#item-title`}>← {t.back}</a>
    <span>{t.archive} / {item.hash}</span>
  </div>

  <section class="weapon-hero" aria-labelledby="weapon-title">
    <img class="weapon-art" src={gameImage(item.screenshot)} alt={detail.name} />
    <div class="weapon-hero-shade" aria-hidden="true"></div>
    <div class="weapon-hero-content">
      <p class="weapon-kicker"><span class="weapon-rule"></span>{t.weapon} <span>/ {item.hash}</span></p>
      <div class="weapon-heading">
        <img src={gameImage(item.icon)} alt="" />
        <div><p class="weapon-tier">{detail.tier} / {detail.type}</p><h1 id="weapon-title">{detail.name}</h1></div>
      </div>
      <p class="weapon-flavor">“{detail.flavor}”</p>
      <div class="weapon-tags">
        <span><img src={gameImage(item.damageIcon)} alt="" />{detail.damage}</span>
        <span>{detail.ammo}</span>
      </div>
    </div>
    <div class="weapon-hero-index" aria-hidden="true">UD / 01<br />ITEM RECORD</div>
  </section>

  <nav class="weapon-section-nav" aria-label={locale === 'es' ? 'Secciones del objeto' : 'Item sections'}>
    <a href="#perks-title">02 / {t.active}</a>
    <a href="#stats-title">03 / {t.baseStats}</a>
    <a href="#config-title">04 / {t.configuration}</a>
    <a href="#lore-title">07 / {t.lore}</a>
    <a href="#raw-json-title" on:click={() => rawExpanded = true}>08 / {t.rawJson}</a>
  </nav>

  <div class="weapon-strip" aria-label={t.performance}>
    <div class="weapon-strip-lead"><small>01 / {t.identity}</small><strong>{t.frame}</strong></div>
    <div class="weapon-strip-stat"><strong>140</strong><span>{t.rpm}</span></div>
    <div class="weapon-strip-stat"><strong>13</strong><span>{t.magazine}</span></div>
    <div class="weapon-strip-stat"><strong>84</strong><span>{t.impact}</span></div>
  </div>

  <a class="weapon-simulator-link" href={`/items/1298672084?lang=${locale}`}>
    <span>{locale === 'es' ? 'NUEVO / LABORATORIO DE ARMAS' : 'NEW / WEAPON LAB'}</span>
    <strong>{locale === 'es' ? 'Prueba cómo cambian las estadísticas de Paradoja Perfecta' : 'See how modifiers change Perfect Paradox stats'}</strong>
    <span aria-hidden="true">↗</span>
  </a>

  <div class="weapon-content">
    <div class="weapon-main-grid">
      <section class="weapon-panel" aria-labelledby="perks-title">
        <div class="weapon-section-title"><div><p>02 / {t.identity}</p><h2 id="perks-title">{t.active}</h2></div><span>02 / 02</span></div>
        <p class="weapon-section-note">{t.activeNote}</p>
        <div class="signature-perks">
          {#each item.perks as perk, index}
            <article class="signature-perk">
              <div class="signature-perk-head"><img src={gameImage(perk.icon)} alt="" loading="lazy" /><div><small>0{index + 1} / EXOTIC PERK</small><h3>{perk.name[locale]}</h3></div></div>
              <p>{perk.description[locale]}</p>
            </article>
          {/each}
        </div>
      </section>

      <section class="weapon-panel stats-panel" aria-labelledby="stats-title">
        <div class="weapon-section-title"><div><p>03 / {t.performance}</p><h2 id="stats-title">{t.baseStats}</h2></div><span>MANIFEST</span></div>
        <p class="weapon-section-note">{t.baseNote}</p>
        <div class="weapon-stat-list">
          {#each bars as stat}
            <div class="weapon-stat"><span>{stat.label[locale]}</span><div class="weapon-stat-track"><i style={`width:${stat.value}%`}></i></div><strong>{stat.value}</strong></div>
          {/each}
        </div>
        <div class="weapon-extra-stats">
          {#each extra as stat}<div><span>{stat.label[locale]}</span><strong>{stat.value}</strong></div>{/each}
        </div>
      </section>
    </div>

    <section class="weapon-configuration" aria-labelledby="config-title">
      <div class="weapon-section-title"><div><p>04 / {t.configuration}</p><h2 id="config-title">{t.initial}</h2></div><span>SOCKETS / 03</span></div>
      <p class="weapon-section-note">{t.initialNote}</p>
      <div class="weapon-plug-grid">
        {#each item.initialPlugs as plug, index}
          <article class="weapon-plug"><small>0{index + 1} / {t.configuration}</small><img src={gameImage(plug.icon)} alt="" loading="lazy" /><h3>{plug.name[locale]}</h3><p>{plug.description[locale]}</p></article>
        {/each}
      </div>
    </section>

    <div class="weapon-bottom-grid">
      <section class="weapon-catalyst" aria-labelledby="catalyst-title">
        <div class="weapon-section-title"><div><p>05 / {t.configuration}</p><h2 id="catalyst-title">{t.catalyst}</h2></div></div>
        <div class="weapon-catalyst-inner"><img src={gameImage(item.catalyst.icon)} alt="" loading="lazy" /><div><h3>{item.catalyst.name[locale]}</h3><p>{item.catalyst.description[locale]}</p></div></div>
        <p class="weapon-section-note">{t.catalystNote}</p>
      </section>

      <section class="weapon-source" aria-labelledby="source-title">
        <div class="weapon-section-title"><div><p>06 / {t.context}</p><h2 id="source-title">{t.obtain}</h2></div></div>
        <strong>{detail.source}</strong>
        <p>{t.obtainNote}</p>
        <div class="weapon-provenance"><span>{t.provenance}</span><span>{t.provenanceText}</span><span>{t.live}</span></div>
      </section>
    </div>

    <section class="weapon-lore" aria-labelledby="lore-title">
      <div><p>07 / {t.context}</p><h2 id="lore-title">{t.lore}</h2><span>DESTINY LORE / {item.hash}</span></div>
      <blockquote>“{detail.flavor}”</blockquote>
      <details><summary>{t.readLore} <span aria-hidden="true">↗</span></summary><div class="weapon-lore-text">{detail.lore}</div></details>
    </section>
    <RawItemJson hash={item.hash} capture={item.capture} {locale} index="08" bind:expanded={rawExpanded} />
  </div>
</main>
{/if}
