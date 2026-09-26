<script>
  import { gameImage } from '$lib/catalog.js';
  import { previewStats } from '$lib/modifiers.js';
  import RawItemJson from '$lib/RawItemJson.svelte';
  import './weapon-simulator.css';

  export let item;
  export let locale;

  let barrelHash = item.modSlots[0].initial;
  let magazineHash = item.modSlots[1].initial;
  let rawExpanded = false;
  $: detail = item.localized[locale];
  $: barrel = item.modSlots[0].options.find((option) => option.hash === barrelHash);
  $: magazine = item.modSlots[1].options.find((option) => option.hash === magazineHash);
  $: projected = previewStats(item, [barrel, magazine]);

  const copy = {
    es: {
      back: 'Volver a Chaquetero', eyebrow: 'Archivo de armas / laboratorio',
      preview: 'Ficha del arma', base: 'Base', projected: 'Configurada',
      slots: 'Opciones del Manifest', options: 'opciones', resultKicker: '01 / Rendimiento',
      choose: 'Configurar', chooseNote: 'Elige una opción por ranura. Toca un icono para ver su efecto.',
      stats: 'Estadísticas', statsNote: 'Valores base frente a la selección actual.',
      reset: 'Restaurar', details: 'Otros valores',
      history: 'Historial del Manifest', historyNote: 'Esta definición se conserva por captura e idioma.',
      raw: 'JSON del Manifest',
      unchanged: 'Definición sin cambios', changed: 'Definición modificada', captureLabel: 'Captura', sameVersion: 'Ambas capturas usan la misma versión Bungie.',
      futureVersion: 'La comparación entre actualizaciones aparecerá cuando se publique otra versión del Manifest.',
      limitation: 'Estimación a partir de valores de inversión y escala del Manifest. Efectos como dispersión, daño de precisión y ajustes del juego no aparecen en las barras. El tamaño del cargador puede variar en el juego.',
      provenance: 'Manifest de Bungie · captura 2 · selección local de ejemplo',
      account: 'No consulta personajes, armas propias ni cuenta de Bungie.'
    },
    en: {
      back: 'Back to Turncoat', eyebrow: 'Weapon archive / lab',
      preview: 'Weapon record', base: 'Base', projected: 'Configured',
      slots: 'Manifest options', options: 'options', resultKicker: '01 / Performance',
      choose: 'Configure', chooseNote: 'Choose one option per socket. Select an icon to see its effect.',
      stats: 'Statistics', statsNote: 'Base values compared with the current selection.',
      reset: 'Reset', details: 'Other values',
      history: 'Manifest history', historyNote: 'This definition is retained by capture and language.',
      raw: 'Manifest JSON',
      unchanged: 'Definition unchanged', changed: 'Definition changed', captureLabel: 'Capture', sameVersion: 'Both captures use the same Bungie version.',
      futureVersion: 'Comparison across updates will appear when another Manifest version is published.',
      limitation: 'Estimate from Manifest investment values and stat scales. Effects such as pellet spread, precision damage and game adjustments are not shown by the bars. Magazine size can differ in game.',
      provenance: 'Bungie Manifest · capture 2 · local sample selection',
      account: 'No character, owned weapon or Bungie account data is queried.'
    }
  };
  $: t = copy[locale];

  function reset() {
    barrelHash = item.modSlots[0].initial;
    magazineHash = item.modSlots[1].initial;
  }
</script>

<main class="sim-page">
  <div class="sim-breadcrumb"><a href={`/items/253843484?lang=${locale}`}>← {t.back}</a><span>ITEM / {item.hash}</span></div>

  <section class="sim-hero" aria-labelledby="sim-title">
    <img class="sim-hero-art" src={gameImage(item.screenshot)} alt={detail.name} />
    <div class="sim-hero-shade" aria-hidden="true"></div>
    <div class="sim-hero-copy">
      <p class="sim-kicker"><span></span>{t.eyebrow} / 02</p>
      <div class="sim-identity">
        <img src={gameImage(item.icon)} alt="" />
        <div><small>{detail.tier} / {detail.type}</small><h1 id="sim-title">{detail.name}</h1></div>
      </div>
      <p class="sim-flavor">“{detail.flavor}”</p>
      <div class="sim-hero-pills"><span>{detail.ammo}</span><span>140 RPM</span><span>MANIFEST / {item.capture}</span></div>
    </div>
    <div class="sim-hero-watermark" aria-hidden="true">UD / LAB</div>
  </section>

  <nav class="sim-section-nav" aria-label={locale === 'es' ? 'Secciones del objeto' : 'Item sections'}>
    <a href="#sim-stats-title">01 / {t.stats}</a>
    <a href="#sim-config-title">02 / {t.choose}</a>
    <a href="#sim-history-title">03 / {t.history}</a>
    <a href="#raw-json-title" on:click={() => rawExpanded = true}>04 / {t.raw}</a>
  </nav>

  <section class="sim-workbench" aria-labelledby="sim-bench-title">
    <div class="sim-intro">
      <div><small>01 / {t.preview}</small><h2 id="sim-bench-title">{t.preview}</h2></div>
      <span class="sim-intro-version">MANIFEST / {item.capture} · {item.hash}</span>
    </div>

    <div class="sim-grid">
      <section class="sim-results" aria-labelledby="sim-stats-title">
        <div class="sim-panel-heading"><div><small>{t.resultKicker}</small><h3 id="sim-stats-title">{t.stats}</h3></div></div>
        <p class="sim-help">{t.statsNote}</p>
        <div class="sim-legend"><span><i></i>{t.base}</span><span><i></i>{t.projected}</span></div>
        <div class="sim-stats">
          {#each item.statLabels as stat}
            {@const base = item.baseDisplay[stat.hash]}
            {@const value = projected[stat.hash]}
            {@const delta = value - base}
            <div class="sim-stat">
              <div class="sim-stat-top"><span>{stat.label[locale]}</span><div><small>{base}</small><strong>{value}</strong><em class:positive={delta > 0} class:negative={delta < 0}>{delta > 0 ? '+' : ''}{delta || '—'}</em></div></div>
              <div class="sim-track"><i class="sim-base-bar" style={`width:${base / (stat.hash === 3871231066 ? 8 : 100) * 100}%`}></i><i class="sim-projected-bar" style={`width:${value / (stat.hash === 3871231066 ? 8 : 100) * 100}%`}></i></div>
            </div>
          {/each}
        </div>
        <h4 class="sim-other-title">{t.details}</h4>
        <div class="sim-fixed">
          {#each item.fixedStats as stat}<div><strong>{stat.value}</strong><span>{stat.label[locale]}</span></div>{/each}
        </div>
        <p class="sim-limitation">{t.limitation}</p>
      </section>

      <section class="sim-selector" aria-labelledby="sim-config-title">
        <div class="sim-panel-heading"><div><small>02 / {t.slots}</small><h3 id="sim-config-title">{t.choose}</h3></div><button type="button" class="sim-reset" on:click={reset}>{t.reset} ↺</button></div>
        <p class="sim-help">{t.chooseNote}</p>
        {#each item.modSlots as slot, slotIndex}
          {@const current = slotIndex === 0 ? barrel : magazine}
          <section class="sim-slot" aria-label={slot.label[locale]}>
            <div class="sim-slot-title"><span>0{slotIndex + 1}</span><h4>{slot.label[locale]}</h4><small>{slot.options.length} {t.options}</small></div>
            <div class="sim-options">
              {#each slot.options as option}
                {@const active = current.hash === option.hash}
                <button
                  class:active
                  type="button"
                  aria-label={`${option.name[locale]}: ${option.description[locale]}`}
                  title={option.name[locale]}
                  aria-pressed={active}
                  on:click={() => slotIndex === 0 ? barrelHash = option.hash : magazineHash = option.hash}
                ><img src={gameImage(option.icon)} alt="" loading="lazy" /></button>
              {/each}
            </div>
            <div class="sim-selected"><img src={gameImage(current.icon)} alt="" /><div><strong>{current.name[locale]}</strong><p>{current.description[locale]}</p></div></div>
          </section>
        {/each}
      </section>
    </div>

    <section class="sim-history" aria-labelledby="sim-history-title">
      <div><small>03 / MANIFEST</small><h2 id="sim-history-title">{t.history}</h2><p>{t.historyNote}</p></div>
      <div class="sim-history-record"><strong>{item.manifestHistory.change === 'unchanged' ? t.unchanged : t.changed}</strong><span>{t.captureLabel} 01 <i></i> {t.captureLabel} 02</span><small>{t.sameVersion}</small></div>
      <p>{t.futureVersion}<br /><code>{item.manifestHistory.version}</code></p>
    </section>
    <RawItemJson hash={item.hash} capture={item.capture} {locale} bind:expanded={rawExpanded} />
    <footer class="sim-footer"><span>{t.provenance}</span><span>{t.account}</span></footer>
  </section>
</main>
