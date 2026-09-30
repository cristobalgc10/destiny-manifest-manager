<script>
  import WeaponConfiguratorStats from './WeaponConfiguratorStats.svelte';
  import { socketOptions, socketGroups, initialSelections, selectedPlugs, signed } from './item-perk-selection.js';
  import './item-perk-inspection.css';

  export let item;
  export let locale = 'es';

  const copy = {
    es: { intro: 'Elige una opción por nodo. Las selecciones de nodos distintos se combinan.',
      possible: 'Opciones del Manifest · No representa tu copia equipada ni comprueba coste o compatibilidad',
      detail: 'Detalle de opción', initial: 'Entrada inicial', option: 'Opción posible',
      effects: 'Aportes del componente', none: 'Sin modificadores numéricos directos',
      conditional: 'Incluye un modificador condicionado que no se suma.',
      loadout: 'Combinación seleccionada', node: 'Nodo', other: 'Otros sockets',
      barrel: 'Cañón', magazine: 'Cargador', intrinsic: 'Rasgo intrínseco',
      origin: 'Rasgo de origen', catalyst: 'Catalizador', perk: 'Ventaja', options: 'opciones posibles',
      show: 'Mostrar variantes adicionales', hide: 'Agrupar variantes' },
    en: { intro: 'Choose one option per node. Selections from different nodes combine.',
      possible: 'Manifest options · Not your equipped copy; cost and compatibility are not checked',
      detail: 'Option details', initial: 'Initial entry', option: 'Possible option',
      effects: 'Component contributions', none: 'No direct numeric modifiers',
      conditional: 'Includes a conditional modifier that is not summed.',
      loadout: 'Selected combination', node: 'Node', other: 'Other sockets',
      barrel: 'Barrel', magazine: 'Magazine', intrinsic: 'Intrinsic trait',
      origin: 'Origin trait', catalyst: 'Catalyst', perk: 'Perk', options: 'possible options',
      show: 'Show additional variants', hide: 'Group variants' }
  };

  $: t = copy[locale] ?? copy.es;
  $: groups = socketGroups(item);
  $: sockets = [...(groups.primary?.sockets ?? []), ...groups.secondary.flatMap((group) => group.sockets)];
  $: hasVariants = sockets.some((socket) => {
    const names = socketOptions(socket).map((plug) => plug.name);
    return names.length !== new Set(names).size;
  });
  let selections = {};
  let focusedIndex = 0;
  let showVariants = false;
  let selectedItemHash;
  $: if (selectedItemHash !== item.hash) {
    selectedItemHash = item.hash;
    selections = initialSelections(sockets);
    focusedIndex = groups.primary?.sockets[0]?.index ?? 0;
    showVariants = false;
  }
  $: active = selectedPlugs(sockets, selections);
  $: focused = active.find(({ socket }) => socket.index === focusedIndex) ?? active[0];

  function select(socket, plug) {
    selections = { ...selections, [socket.index]:
      selections[socket.index] === plug.hash && !socket.initial ? null : plug.hash };
    focusedIndex = socket.index;
  }

  function socketLabel(socket) {
    const role = (socket.plug_category_identifiers ?? []).find((value) =>
      !value.startsWith('crafting.recipes')) ?? '';
    if (role === 'intrinsics') return t.intrinsic;
    if (role === 'barrels') return t.barrel;
    if (role.startsWith('magazines')) return t.magazine;
    if (role === 'origins') return t.origin;
    if ((socket.plug_category_identifiers ?? []).some((value) =>
      value.includes('exotic.masterwork') || value.includes('repackage') && value.includes('masterwork'))) return t.catalyst;
    if (role === 'frames') {
      const position = sockets.filter((entry) => entry.index <= socket.index &&
        entry.plug_category_identifiers?.includes('frames')).length;
      return `${t.perk} ${position}`;
    }
    return socket.socket_type_name || `${t.node} ${socket.index + 1}`;
  }

  function visibleOptions(socket) {
    const options = socketOptions(socket);
    if (showVariants) return options;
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

{#snippet nodeTree(group)}
  <div class="perk-tree-scroll">
    <div class="perk-tree" style={`--perk-node-count:${group.sockets.length}`} role="group" aria-label={group.name || t.other}>
      {#each group.sockets as socket}
        <div class="perk-node">
          <div class="perk-node-heading"><small>{socketLabel(socket)}</small><strong>{socket.initial?.name ?? `${visibleOptions(socket).length} ${t.options}`}</strong></div>
          <div class="perk-node-options">
            {#each visibleOptions(socket) as plug}
              <button type="button" class:selected={selections[socket.index] === plug.hash} class:focused={focusedIndex === socket.index && selections[socket.index] === plug.hash} aria-pressed={selections[socket.index] === plug.hash} aria-label={`${socketLabel(socket)}: ${optionLabel(socket, plug)}`} title={optionLabel(socket, plug)} on:click={() => select(socket, plug)}>
                {#if plug.icon}<img src={plug.icon} alt="" loading="lazy" />{:else}<span aria-hidden="true">✦</span>{/if}
              </button>
            {/each}
          </div>
        </div>
      {/each}
    </div>
  </div>
{/snippet}

<div class="perk-inspection">
  <div class="perk-inspection-heading">
    <div><h3>{groups.primary?.name || t.other}</h3><p>{t.intro}</p></div>
    <div class="perk-inspection-controls"><span>{t.possible}</span>
      {#if hasVariants}<button type="button" aria-pressed={showVariants} on:click={() => showVariants = !showVariants}>{showVariants ? t.hide : t.show}</button>{/if}
    </div>
  </div>

  <div class="perk-inspection-grid" class:no-stats={!item.stats?.length}>
    <div class="perk-inspection-main">
      {#if groups.primary}{@render nodeTree(groups.primary)}{/if}
      {#each groups.secondary as group}
        <details class="perk-auxiliary"><summary>{group.name || t.other} · {group.sockets.length}</summary>{@render nodeTree(group)}</details>
      {/each}

      <div class="perk-combination"><h4>{t.loadout} · {active.length}/{sockets.length}</h4><div>
        {#each active as { socket, plug }}<button type="button" class:focused={focusedIndex === socket.index} title={plug.name} aria-label={`${t.detail}: ${plug.name}`} on:click={() => focusedIndex = socket.index}>{#if plug.icon}<img src={plug.icon} alt="" />{:else}<span>✦</span>{/if}<span>{plug.name}</span></button>{/each}
      </div></div>

      {#if focused}
        <section class="perk-detail"><p class="item-kicker">{t.detail}</p><div class="perk-detail-title">{#if focused.plug.icon}<img src={focused.plug.icon} alt="" />{/if}<div><small>{focused.plug.hash === focused.socket.initial?.hash ? t.initial : t.option}</small><h3>{focused.plug.name}</h3></div></div>
          {#if focused.plug.description}<p>{focused.plug.description}</p>{/if}
          <h4>{t.effects}</h4>
          {#each (focused.plug.investment_stats ?? []).filter((stat) => !stat.conditional && stat.value) as stat}
            <div class="perk-detail-effect"><span>{item.stats?.find((entry) => entry.hash === stat.stat_hash)?.name ?? stat.stat_hash}</span><strong class:positive={stat.value > 0} class:negative={stat.value < 0}>{signed(stat.value)}</strong></div>
          {:else}<p class="perk-no-effects">{t.none}</p>{/each}
          {#if focused.plug.investment_stats?.some((stat) => stat.conditional)}<p class="perk-conditional">{t.conditional}</p>{/if}
        </section>
      {/if}
    </div>
    {#if item.stats?.length}<WeaponConfiguratorStats {item} {sockets} {selections} {locale} />{/if}
  </div>
</div>
