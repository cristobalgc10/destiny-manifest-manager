<script>
  import { relatedComponents, sourceHref, sourcePresentation, summaryPerks, summarySources, summaryStats } from './item-detail.js';

  export let item;
  export let locale = 'es';
  export let openTab = () => {};

  $: stats = summaryStats(item);
  $: perks = summaryPerks(item);
  $: hasStats = stats.bars.length || stats.metrics.length;
  $: sources = summarySources(item.sources ?? []);
  $: hasCurrentVendor = (item.sources ?? []).some((source) => source.type === 'observed_vendor' && source.current_cycle);
  $: hasObservedActivity = (item.sources ?? []).some((source) => source.type === 'observed_activity_reward');
  $: related = relatedComponents(item);
  $: t = locale === 'es' ? {
    stats: 'Estadísticas', perks: 'Ventajas y modificadores', initial: 'Entradas iniciales del Manifest',
    facts: 'Resumen del objeto', sources: 'Fuentes y disponibilidad', sourceMore: 'Ver fuentes y evidencia',
    perksMore: 'Ver todas las ventajas', lore: 'Historia', related: 'Componentes relacionados',
    relatedMore: 'Ver configuración', type: 'Tipo', tier: 'Rareza', ammo: 'Munición',
    element: 'Elemento', class: 'Clase', energy: 'Coste de energía', capture: 'Captura',
    noSources: 'No tenemos una fuente comprobada para este objeto.',
    unconfirmed: 'Disponibilidad actual sin confirmar',
    activityStatus: 'Recompensa observada para una clase; disponibilidad actual por confirmar',
    staticSourceNote: 'Las pistas y catálogos del Manifest no confirman una oferta vigente.',
    base: 'Valores de la definición; tu copia puede variar.',
    classes: ['Titán', 'Cazador', 'Hechicero'], ammoTypes: ['Sin tipo', 'Principal', 'Especial', 'Pesada']
  } : {
    stats: 'Stats', perks: 'Perks and modifiers', initial: 'Initial Manifest entries',
    facts: 'Item overview', sources: 'Sources and availability', sourceMore: 'View sources and evidence',
    perksMore: 'View all perks', lore: 'Lore', related: 'Related components',
    relatedMore: 'View configuration', type: 'Type', tier: 'Rarity', ammo: 'Ammo',
    element: 'Element', class: 'Class', energy: 'Energy cost', capture: 'Capture',
    noSources: 'No verified source for this item yet.',
    unconfirmed: 'Current availability unconfirmed',
    activityStatus: 'Reward observed for one class; current availability unconfirmed',
    staticSourceNote: 'Manifest hints and catalogs do not confirm a current offer.',
    base: 'Definition values; your copy may differ.',
    classes: ['Titan', 'Hunter', 'Warlock'], ammoTypes: ['Unspecified', 'Primary', 'Special', 'Heavy']
  };
</script>

<section id="summary" class="item-overview" aria-labelledby="summary-title">
  <h2 id="summary-title" class="visually-hidden">{locale === 'es' ? 'Resumen' : 'Overview'}</h2>
  <div class="item-overview-grid" class:without-stats={!hasStats} class:without-perks={!perks.length} class:only-sidebar={!hasStats && !perks.length}>
    {#if hasStats}
    <section class="overview-card overview-stats" aria-labelledby="overview-stats-title">
      <h3 id="overview-stats-title"><span aria-hidden="true">✣</span>{t.stats}</h3>
        <div class="overview-stat-list">
          {#each stats.bars as stat}
            <div class="overview-stat"><span>{stat.name}</span><div class="overview-stat-track" aria-hidden="true"><i style={`width:${Math.min(100, Math.max(0, stat.value))}%`}></i></div><strong>{stat.value}</strong></div>
          {/each}
        </div>
        {#if stats.metrics.length}
          <div class="overview-metrics">
            {#each stats.metrics as stat}<div><span>{stat.name}</span><strong>{stat.value}</strong></div>{/each}
          </div>
        {/if}
        <p class="overview-footnote">{t.base}</p>
    </section>
    {/if}

    {#if perks.length}
    <section class="overview-card overview-perks" aria-labelledby="overview-perks-title">
      <h3 id="overview-perks-title"><span aria-hidden="true">✧</span>{t.perks}</h3>
        <p class="overview-eyebrow">{t.initial}</p>
        <div class="overview-perk-list">
          {#each perks as perk, index}
            <article class:featured={index === 0} class="overview-perk">
              {#if perk.icon}<img src={perk.icon} alt="" loading="lazy" />{:else}<span class="overview-perk-symbol" aria-hidden="true">✧</span>{/if}
              <div><strong>{perk.name}</strong>{#if perk.description}<p>{perk.description}</p>{/if}</div>
            </article>
          {/each}
        </div>
        <button type="button" class="overview-text-link" on:click={() => openTab('perks')}>{t.perksMore} ↗</button>
    </section>
    {/if}

    <div class="overview-sidebar">
      <section class="overview-card" aria-labelledby="overview-facts-title">
        <h3 id="overview-facts-title"><span aria-hidden="true">◇</span>{t.facts}</h3>
        <dl class="overview-facts">
          {#if item.item_type}<div><dt>{t.type}</dt><dd>{item.item_type}</dd></div>{/if}
          {#if item.tier}<div><dt>{t.tier}</dt><dd class="overview-gold">{item.tier}</dd></div>{/if}
          {#if item.traits?.ammo_type}<div><dt>{t.ammo}</dt><dd>{t.ammoTypes[item.traits.ammo_type] ?? item.traits.ammo_type}</dd></div>{/if}
          {#if item.traits?.damage && !item.traits.damage.unresolved}<div><dt>{t.element}</dt><dd>{#if item.traits.damage.icon}<img src={item.traits.damage.icon} alt="" />{/if}{item.traits.damage.name}</dd></div>{/if}
          {#if Number.isInteger(item.class_type) && item.class_type >= 0 && item.class_type <= 2}<div><dt>{t.class}</dt><dd>{t.classes[item.class_type]}</dd></div>{/if}
          {#if item.context?.energy_cost != null}<div><dt>{t.energy}</dt><dd>{item.context.energy_cost}</dd></div>{/if}
          <div><dt>{t.capture}</dt><dd>#{item.manifest_capture_id}</dd></div>
        </dl>
      </section>

      <section class="overview-card" aria-labelledby="overview-sources-title">
        <h3 id="overview-sources-title"><span aria-hidden="true">⌖</span>{t.sources}</h3>
        {#if sources.length && !hasCurrentVendor}
          <p class="overview-source-status">{hasObservedActivity ? t.activityStatus : t.unconfirmed}</p>
        {/if}
        {#if sources.length}
          <div class="overview-source-list">
            {#each sources as source}
              <div class="overview-source">
                <small>{sourcePresentation(source, locale)}</small>
                {#if source.url}<a href={sourceHref(source, locale)}>{source.name} ↗</a>{:else}<strong>{source.name || source.text}</strong>{/if}
                {#if source.text && source.name}<span>{source.text}</span>{/if}
              </div>
            {/each}
          </div>
          {#if !hasCurrentVendor && !hasObservedActivity}<p class="overview-source-note">{t.staticSourceNote}</p>{/if}
        {:else}<p class="overview-empty">{t.noSources}</p>{/if}
        <button type="button" class="overview-text-link" on:click={() => openTab('sources')}>{t.sourceMore} ↗</button>
      </section>

      {#if item.context?.lore || item.description || item.flavor_text}
        <section class="overview-card overview-lore" aria-labelledby="overview-lore-title">
          <h3 id="overview-lore-title"><span aria-hidden="true">❖</span>{t.lore}</h3>
          <p>{(item.context?.lore || item.description || item.flavor_text).split('\n\n')[0]}</p>
          {#if item.context?.lore}<button type="button" class="overview-text-link" on:click={() => openTab('lore')}>{locale === 'es' ? 'Leer historia completa' : 'Read full lore'} ↗</button>{/if}
        </section>
      {/if}
      {#if item.context?.note}
        <section class="overview-card overview-note" aria-labelledby="overview-note-title">
          <h3 id="overview-note-title"><span aria-hidden="true">◇</span>{locale === 'es' ? 'Nota del Manifest' : 'Manifest note'}</h3>
          <p>{item.context.note}</p>
        </section>
      {/if}
    </div>
    {#if related.length}
    <section class="overview-card overview-related" aria-labelledby="overview-related-title">
      <div class="overview-card-title"><h3 id="overview-related-title"><span aria-hidden="true">✧</span>{t.related}</h3><button type="button" class="overview-text-link" on:click={() => openTab('perks')}>{t.relatedMore} ↗</button></div>
      <div class="overview-related-list">
        {#each related as option}<a href={`/items/${option.hash}?lang=${locale}`}><img src={option.icon} alt="" loading="lazy" /><span>{option.name}</span></a>{/each}
      </div>
    </section>
    {/if}
  </div>
</section>

<style>
  .item-overview{display:grid;gap:12px;min-width:0}
  .visually-hidden{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
  .item-overview-grid{display:grid;grid-template-columns:minmax(0,1.03fr) minmax(0,1.24fr) minmax(260px,.86fr);align-items:start;gap:12px;min-width:0}
  .overview-sidebar{grid-column:3;grid-row:1/3}.overview-related{grid-column:1/3;grid-row:2}
  .item-overview-grid.without-stats,.item-overview-grid.without-perks{grid-template-columns:minmax(0,1.5fr) minmax(260px,.86fr)}.item-overview-grid.only-sidebar{grid-template-columns:1fr}
  .item-overview-grid.without-stats .overview-sidebar,.item-overview-grid.without-perks .overview-sidebar{grid-column:2;grid-row:1/3}
  .item-overview-grid.without-stats .overview-related,.item-overview-grid.without-perks .overview-related{grid-column:1;grid-row:2}
  .item-overview-grid.only-sidebar .overview-sidebar{grid-column:1;grid-row:1}.item-overview-grid.only-sidebar .overview-related{grid-column:1;grid-row:2}
  .overview-card{min-width:0;padding:18px;border:1px solid #31515a;background:linear-gradient(145deg,#0b252d,#071d24 75%)}
  .overview-card h3{display:flex;align-items:center;gap:10px;margin:0 0 14px;padding-bottom:10px;border-bottom:1px solid #31515a;color:#ecd6a0;font-size:13px;font-weight:600;letter-spacing:.09em;text-transform:uppercase}
  .overview-card h3>span{color:#e5c678;font-size:20px;line-height:1}
  .overview-sidebar{display:grid;align-content:start;gap:12px;min-width:0}
  .overview-stat-list{display:grid;gap:9px}
  .overview-stat{display:grid;grid-template-columns:minmax(116px,1.2fr) minmax(55px,1.7fr) 30px;align-items:center;gap:10px;min-height:22px;font-size:13px}
  .overview-stat span{min-width:0;color:#bdd2d8;line-height:1.3}.overview-stat strong,.overview-metrics strong{color:#f5f3eb;text-align:right;font-size:13px}
  .overview-stat-track{height:14px;background:#173640}.overview-stat-track i{display:block;height:100%;background:linear-gradient(90deg,#bfd2dc,#f3f2ed)}
  .overview-metrics{display:grid;gap:7px;margin-top:17px;padding-top:14px;border-top:1px solid #31515a}
  .overview-metrics>div{display:flex;justify-content:space-between;gap:12px;color:#bdd2d8;font-size:13px}
  .overview-footnote,.overview-empty{margin:14px 0 0;color:#a5c4cc;font-size:12px;line-height:1.5}
  .overview-eyebrow{margin:0 0 10px;color:#aed2df;font-size:11px;letter-spacing:.08em;text-transform:uppercase}
  .overview-perk-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
  .overview-perk{display:flex;align-items:start;gap:11px;min-width:0;min-height:98px;padding:11px;border:1px solid #25434d;background:#061c24}
  .overview-perk.featured{grid-column:1/-1;min-height:92px}
  .overview-perk img,.overview-perk-symbol{width:52px;height:52px;flex:none;object-fit:cover;border:1px solid #466168}
  .overview-perk-symbol{display:grid;place-items:center;color:#d8c48d;font-size:22px}
  .overview-perk>div{min-width:0}.overview-perk strong{display:block;color:#f5f3ed;font-size:13px;line-height:1.3}.overview-perk p{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;line-clamp:3;overflow:hidden;margin:5px 0 0;color:#abc7d0;font-size:12px;line-height:1.4;white-space:pre-line}
  .overview-text-link{display:inline-flex;align-items:center;gap:4px;min-height:36px;padding:5px 0;border:0;background:none;color:#f0cc86;cursor:pointer;font:inherit;font-size:12px;text-align:left;text-decoration:none}.overview-text-link:hover{text-decoration:underline}.overview-text-link:focus-visible,.overview-related-list a:focus-visible,.overview-source a:focus-visible{outline:2px solid #f5d78b;outline-offset:3px}
  .overview-perks>.overview-text-link{margin-top:13px}
  .overview-facts{display:grid;gap:1px;margin:0}.overview-facts>div{display:grid;grid-template-columns:minmax(70px,1fr) minmax(0,1.15fr);gap:10px;padding:6px 7px;font-size:12px}.overview-facts>div:nth-child(even){background:#102d35}.overview-facts dt{color:#a6c4cd}.overview-facts dd{display:flex;align-items:center;gap:5px;min-width:0;margin:0;color:#ecf0ec;overflow-wrap:anywhere}.overview-facts dd.overview-gold{color:#e6c77f}.overview-facts dd img{width:16px;height:16px}
  .overview-source-list{display:grid;gap:9px}.overview-source{display:grid;gap:4px;padding:8px 0;border-bottom:1px solid #274550}.overview-source:first-child{padding-top:0}.overview-source small{color:#b6d1d9;font-size:11px;letter-spacing:.04em;text-transform:uppercase}.overview-source strong,.overview-source a{color:#f0eee6;font-size:13px;font-weight:650;line-height:1.35;text-decoration:none}.overview-source a:hover{text-decoration:underline}.overview-source>span{color:#a8c5cd;font-size:12px}.overview-source-status{margin:0 0 13px;padding:8px 10px;border-left:2px solid #d9bd77;background:#172e34;color:#f3dca9;font-size:12px;line-height:1.4}.overview-source-note{margin:10px 0 0;color:#abc7d0;font-size:12px;line-height:1.45}.overview-sidebar .overview-text-link{margin-top:10px}
  .overview-lore p{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;line-clamp:3;overflow:hidden;margin:0;color:#b7d0d5;font-size:12px;font-style:italic;line-height:1.5}.overview-lore .overview-text-link{margin-top:10px}
  .overview-note p{margin:0;color:#b7d0d5;font-size:12px;line-height:1.5}
  .overview-related{padding-bottom:14px}.overview-card-title{display:flex;justify-content:space-between;align-items:start;gap:12px;border-bottom:1px solid #31515a}.overview-card-title h3{margin-bottom:0;border:0}.overview-card-title .overview-text-link{padding-top:3px}.overview-related-list{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:10px}.overview-related-list a{display:flex;align-items:center;gap:9px;min-width:0;padding:7px;border:1px solid #25434d;background:#061c24;color:#f0eee6;font-size:11px;font-weight:600;text-decoration:none}.overview-related-list a:hover{border-color:#cdb978}.overview-related-list img{width:45px;height:45px;flex:none;object-fit:cover}.overview-related-list span{min-width:0;overflow:hidden;text-overflow:ellipsis}
  @media(max-width:1220px){.item-overview-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.item-overview-grid.without-stats,.item-overview-grid.without-perks{grid-template-columns:repeat(2,minmax(0,1fr))}.item-overview-grid.only-sidebar{grid-template-columns:1fr}.overview-sidebar{grid-column:1/-1;grid-row:auto;grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}.item-overview-grid.without-stats .overview-sidebar,.item-overview-grid.without-perks .overview-sidebar{grid-column:2;grid-row:1/3;grid-template-columns:1fr}.item-overview-grid.only-sidebar .overview-sidebar{grid-column:1;grid-row:1;grid-template-columns:repeat(2,minmax(0,1fr))}.overview-related{grid-column:1/-1;grid-row:auto}.item-overview-grid.without-stats .overview-related,.item-overview-grid.without-perks .overview-related{grid-column:1;grid-row:2}.item-overview-grid.only-sidebar .overview-related{grid-column:1;grid-row:2}.overview-lore{grid-column:1/-1}}
  @media(max-width:760px){.item-overview-grid,.item-overview-grid.without-stats,.item-overview-grid.without-perks,.item-overview-grid.only-sidebar{grid-template-columns:1fr}.overview-sidebar,.item-overview-grid.without-stats .overview-sidebar,.item-overview-grid.without-perks .overview-sidebar,.item-overview-grid.only-sidebar .overview-sidebar{grid-column:1;grid-template-columns:1fr}.overview-related,.item-overview-grid.without-stats .overview-related,.item-overview-grid.without-perks .overview-related,.item-overview-grid.only-sidebar .overview-related{grid-column:1}.overview-lore{grid-column:auto}.overview-related-list{grid-template-columns:repeat(2,minmax(0,1fr))}}
  @media(max-width:430px){.overview-card{padding:14px}.overview-perk-list{grid-template-columns:1fr}.overview-perk.featured{grid-column:auto}.overview-stat{grid-template-columns:minmax(100px,1.15fr) minmax(38px,1fr) 25px;gap:6px;font-size:12px}.overview-related-list{grid-template-columns:1fr 1fr}.overview-related-list img{width:36px;height:36px}.overview-related-list a{font-size:11px}.overview-text-link{min-height:44px}}
</style>
