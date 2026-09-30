<script>
  import { summaryStats } from './item-detail.js';
  import { configuredStats, signed } from './item-perk-selection.js';
  import './item-perk-inspection.css';

  export let item;
  export let sockets = [];
  export let selections = {};
  export let locale = 'es';
  export let summary = false;

  $: projected = summary
    ? (item.stats ?? []).map((stat) => ({ ...stat, configured_value: stat.value, change: null }))
    : configuredStats(item, sockets, selections);
  $: groups = summaryStats({ ...item, stats: projected });
  $: ready = Array.isArray(item.investment_stats) && !!item.stat_group?.scaled_stats?.length;
  $: changed = projected.some((stat) => stat.change !== null && stat.change !== 0);

  function width(value, maximum) {
    return `${Math.min(100, Math.max(0, (value / (maximum || 100)) * 100))}%`;
  }
</script>

<aside class="perk-config-stats" class:summary aria-label={summary ? (locale === 'es' ? 'Estadísticas base' : 'Base stats') : (locale === 'es' ? 'Estadísticas de la configuración' : 'Configuration stats')}>
  <div class="perk-config-heading"><span aria-hidden="true">✣</span><div><h3>{locale === 'es' ? 'Estadísticas' : 'Stats'}</h3><small>{summary ? (locale === 'es' ? 'Valores base' : 'Base values') : (locale === 'es' ? 'Configuración estimada' : 'Estimated configuration')}</small></div></div>
  <div class="perk-config-bars">
    {#each groups.bars as stat}
      <div class="perk-config-row" class:modified={!!stat.change}>
        <span class="perk-config-name">{stat.name}</span>
        <div class="perk-config-track" role="img" aria-label={`${stat.name}: ${stat.configured_value}; base ${stat.value}${stat.change ? `; ${signed(stat.change)}` : ''}`}>
          <span class="perk-config-base" style:width={width(stat.value, stat.display_maximum)}></span>
          <span class="perk-config-current" class:changed={!!stat.change} style:width={width(stat.configured_value, stat.display_maximum)}></span>
          {#if stat.change}<span class="perk-config-base-marker" style:left={width(stat.value, stat.display_maximum)}></span>{/if}
        </div>
        <span class="perk-config-value"><strong>{stat.configured_value}</strong>
          {#if stat.change}<small class:positive={stat.change > 0} class:negative={stat.change < 0}>{signed(stat.change)}</small>{/if}
        </span>
      </div>
    {/each}
  </div>
  {#if groups.metrics.length}<div class="perk-config-metrics">
    {#each groups.metrics as stat}<div><span>{stat.name}</span><strong>{stat.configured_value}</strong>{#if stat.change}<small class:positive={stat.change > 0} class:negative={stat.change < 0}>{signed(stat.change)}</small>{/if}</div>{/each}
  </div>{/if}
  {#if summary}
    <p class="perk-config-note">{locale === 'es' ? 'Valores de la definición; tu copia puede variar.' : 'Definition values; your copy may differ.'}</p>
  {:else}
    {#if changed}<p class="perk-config-legend"><span></span>Base<i></i>{locale === 'es' ? 'Selección' : 'Selection'}</p>{/if}
    {#if !ready}<p class="perk-config-note">{locale === 'es' ? 'El Manifest no aporta una escala suficiente para calcular cambios visibles de este objeto.' : 'The Manifest does not provide enough scaling data to calculate visible changes for this item.'}</p>
    {:else}<p class="perk-config-note">{locale === 'es' ? 'Estimación basada en la interpolación del Manifest. Los efectos dinámicos y tu copia pueden variar.' : 'Estimate based on Manifest interpolation. Dynamic effects and your copy may differ.'}</p>{/if}
    {#if ready && !changed}<p class="perk-config-hint">{locale === 'es' ? 'Selecciona opciones de distintos nodos para comparar.' : 'Select options from different nodes to compare.'}</p>{/if}
  {/if}
</aside>
