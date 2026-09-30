<script>
  import WeaponConfiguratorStats from './WeaponConfiguratorStats.svelte';
  import { socketOptions, perkSockets, initialSelections, selectedPlugs, signed } from './item-perk-selection.js';
  import './item-perk-inspection.css';

  export let item;
  export let locale = 'es';

  const copy = {
    es: { title: 'Árbol de ventajas', intro: 'Elige una opción por nodo. Las selecciones de nodos distintos se combinan.',
      possible: 'Configuración posible del Manifest · No representa tu copia equipada', active: 'Selección actual',
      detail: 'Detalle de ventaja', initial: 'Entrada inicial', option: 'Opción posible', effects: 'Aportes del componente',
      stats: 'Estadísticas y aportes', base: 'Valor base visible', total: 'Aporte activo', difference: 'Cambio al elegir',
      note: 'Los aportes son valores de inversión del Manifest. No se suman directamente a las barras visibles; el juego aplica escalas y efectos adicionales.',
      none: 'Sin modificadores numéricos directos', conditional: 'Incluye un modificador condicionado que no se suma.',
      loadout: 'Combinación seleccionada', node: 'Nodo', catalyst: 'Catalizador' },
    en: { title: 'Perk tree', intro: 'Choose one option per node. Selections from different nodes combine.',
      possible: 'Possible Manifest configuration · Not your equipped copy', active: 'Current selection',
      detail: 'Perk details', initial: 'Initial entry', option: 'Possible option', effects: 'Component contributions',
      stats: 'Stats and contributions', base: 'Visible base value', total: 'Active contribution', difference: 'Change on selection',
      note: 'Contributions are Manifest investment values. They cannot be added directly to visible bars; the game applies scales and other effects.',
      none: 'No direct numeric modifiers', conditional: 'Includes a conditional modifier that is not summed.',
      loadout: 'Selected combination', node: 'Node', catalyst: 'Catalyst' }
  };

  $: t = copy[locale] ?? copy.es;
  $: sockets = perkSockets(item);
  $: auxiliarySockets = item.hash === '193009988'
    ? (item.sockets ?? []).filter((socket) => !sockets.some((shown) => shown.index === socket.index)) : [];
  $: hasInvestmentData = sockets.some((socket) => socketOptions(socket).some((plug) => Array.isArray(plug.investment_stats)));
  let selections = {};
  let focusedIndex = 0;
  let showVariants = false;
  let selectedItemHash;
  $: if (selectedItemHash !== item.hash) {
    selectedItemHash = item.hash;
    selections = initialSelections(sockets);
    focusedIndex = 0;
    showVariants = false;
  }
  $: if (sockets.length && !Object.keys(selections).length) selections = initialSelections(sockets);
  $: active = selectedPlugs(sockets, selections);
  $: focused = active.find(({ socket }) => socket.index === focusedIndex) ?? active[0];

  function select(socket, plug) {
    selections = { ...selections, [socket.index]:
      selections[socket.index] === plug.hash && !socket.initial ? null : plug.hash };
    focusedIndex = socket.index;
  }

  function socketLabel(index) {
    if (item.hash === '193009988') {
      const labels = locale === 'es'
        ? { 0: 'Armazón', 1: 'Cañón', 2: 'Cargador', 3: 'Ventaja 1', 4: 'Ventaja 2', 8: 'Rasgo de origen' }
        : { 0: 'Frame', 1: 'Barrel', 2: 'Magazine', 3: 'Perk 1', 4: 'Perk 2', 8: 'Origin trait' };
      return labels[index] ?? `${t.node} ${index + 1}`;
    }
    const labels = locale === 'es'
      ? ['Rasgo intrínseco', 'Cañón', 'Munición', 'Ventaja', 'Culata']
      : ['Intrinsic trait', 'Barrel', 'Magazine', 'Trait', 'Stock'];
    return index === 10 ? t.catalyst : labels[index] ?? `${t.node} ${index + 1}`;
  }

  function visibleOptions(socket) {
    const options = socketOptions(socket);
    if (item.hash !== '193009988' || showVariants) return options;
    const byName = new Map();
    for (const plug of options) {
      if (!byName.has(plug.name) || selections[socket.index] === plug.hash) byName.set(plug.name, plug);
    }
    return [...byName.values()];
  }

  function optionLabel(socket, plug) {
    const matches = socketOptions(socket).filter((option) => option.name === plug.name);
    if (matches.length < 2) return plug.name;
    const position = matches.findIndex((option) => option.hash === plug.hash);
    return position ? `${plug.name} · ${locale === 'es' ? 'variante' : 'variant'} ${position + 1}` : plug.name;
  }
</script>

<div class="perk-inspection">
  <div class="perk-inspection-heading">
    <div><p>{t.intro}</p></div>
    <div class="perk-inspection-controls"><span>{t.possible}</span>
      {#if item.hash === '193009988'}<button type="button" aria-pressed={showVariants} on:click={() => showVariants = !showVariants}>{showVariants ? (locale === 'es' ? 'Agrupar variantes' : 'Group variants') : (locale === 'es' ? 'Mostrar variantes adicionales' : 'Show additional variants')}</button>{/if}
    </div>
  </div>

  <div class="perk-inspection-grid">
    <div class="perk-inspection-main">
      <div class="perk-tree-scroll">
        <div class="perk-tree" role="group" aria-label={t.title}>
          {#each sockets as socket}
            <div class="perk-node">
              <div class="perk-node-heading"><small>{socketLabel(socket.index)}</small><strong>{socket.initial?.name ?? `${visibleOptions(socket).length} ${locale === 'es' ? 'opciones posibles' : 'possible options'}`}</strong></div>
              <div class="perk-node-options">
                {#each visibleOptions(socket) as plug}
                  <button type="button" class:selected={selections[socket.index] === plug.hash} class:focused={focusedIndex === socket.index && selections[socket.index] === plug.hash} aria-pressed={selections[socket.index] === plug.hash} aria-label={`${socketLabel(socket.index)}: ${optionLabel(socket, plug)}`} title={optionLabel(socket, plug)} on:click={() => select(socket, plug)}>
                    {#if plug.icon}<img src={plug.icon} alt="" loading="lazy" />{:else}<span aria-hidden="true">✦</span>{/if}
                  </button>
                {/each}
              </div>
            </div>
          {/each}
        </div>
      </div>

      <div class="perk-combination"><h4>{t.loadout} · {active.length}/{sockets.length}</h4><div>
        {#each active as { socket, plug }}<button type="button" class:focused={focusedIndex === socket.index} title={plug.name} aria-label={`${t.detail}: ${plug.name}`} on:click={() => focusedIndex = socket.index}>{#if plug.icon}<img src={plug.icon} alt="" />{:else}<span>✦</span>{/if}<span>{plug.name}</span></button>{/each}
      </div></div>

      {#if focused}
        <section class="perk-detail"><p class="item-kicker">{t.detail}</p><div class="perk-detail-title">{#if focused.plug.icon}<img src={focused.plug.icon} alt="" />{/if}<div><small>{focused.plug.hash === focused.socket.initial?.hash ? t.initial : t.option}</small><h3>{focused.plug.name}</h3></div></div>
          {#if focused.plug.description}<p>{focused.plug.description}</p>{/if}
          <h4>{t.effects}</h4>
          {#each (focused.plug.investment_stats ?? []).filter((stat) => !stat.conditional && stat.value) as stat}
            <div class="perk-detail-effect"><span>{item.stats?.find((entry) => entry.hash === stat.stat_hash)?.name ?? stat.stat_hash}</span><strong class:positive={stat.value > 0} class:negative={stat.value < 0}>{signed(stat.value)}</strong></div>
          {:else}<p class="perk-no-effects">{hasInvestmentData ? t.none : (locale === 'es' ? 'Aportes pendientes de la actualización de datos públicos.' : 'Contributions await the public data update.')}</p>{/each}
          {#if focused.plug.investment_stats?.some((stat) => stat.conditional)}<p class="perk-conditional">{t.conditional}</p>{/if}
        </section>
      {/if}
    </div>
    <WeaponConfiguratorStats {item} {sockets} {selections} {locale} />
  </div>

  {#if auxiliarySockets.length}
    <details class="perk-auxiliary"><summary>{locale === 'es' ? 'Otros sockets del Manifest' : 'Other Manifest sockets'} · {auxiliarySockets.length}</summary>
      <div>{#each auxiliarySockets as socket}<span>{socket.initial?.name ?? `${t.node} ${socket.index + 1}`} <small>#{socket.index + 1} · {socket.possible_count} {locale === 'es' ? 'opciones' : 'options'}</small></span>{/each}</div>
    </details>
  {/if}
</div>
