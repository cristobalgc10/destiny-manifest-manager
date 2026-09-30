export function socketOptions(socket) {
  const seen = new Set();
  return [socket.initial, ...(socket.reusable ?? []), ...(socket.randomized ?? [])]
    .filter((plug) => {
      if (!plug?.hash || plug.unresolved || seen.has(plug.hash)) return false;
      seen.add(plug.hash);
      return true;
    });
}

export function socketGroups(item) {
  const available = (item.sockets ?? []).filter((socket) =>
    socket.default_visible !== false && socketOptions(socket).length);
  if (!available.length) return { primary: null, secondary: [] };
  const categories = (item.socket_categories ?? []).map((category) => ({
    ...category, sockets: available.filter((socket) => socket.category_hash === category.hash)
  })).filter((category) => category.sockets.length);
  const categorized = new Set(categories.flatMap((category) => category.sockets.map((socket) => socket.index)));
  const other = available.filter((socket) => !categorized.has(socket.index));
  if (other.length) categories.push({ hash: '', name: '', style: null, sockets: other });

  if (item.item_type_code === 3) {
    const weapon = categories.filter((category) => category.style === 1 || category.style === 6);
    const primarySockets = available.filter((socket) => {
      const identifiers = socket.plug_category_identifiers ?? [];
      if (identifiers.some((identifier) => identifier.includes('trackers'))) return false;
      return weapon.some((category) => category.sockets.includes(socket)) ||
        identifiers.some((identifier) => identifier.includes('exotic.masterwork') ||
          (identifier.includes('repackage') && identifier.includes('masterwork')));
    });
    if (primarySockets.length) {
      const primaryIndexes = new Set(primarySockets.map((socket) => socket.index));
      const secondary = categories.map((category) => ({ ...category,
        name: weapon.includes(category) ? '' : category.name,
        sockets: category.sockets.filter((socket) => !primaryIndexes.has(socket.index))
      })).filter((category) => category.sockets.length);
      return { primary: { name: weapon.find((category) => category.style === 1)?.name
        ?? weapon[0].name, sockets: primarySockets }, secondary };
    }
  }

  const primary = categories.reduce((best, category) =>
    category.sockets.length > best.sockets.length ? category : best);
  return { primary, secondary: categories.filter((category) => category !== primary) };
}

export function initialSelections(sockets) {
  return Object.fromEntries(sockets.map((socket) => [socket.index,
    socketOptions(socket).find((option) => option.hash === socket.initial?.hash)?.hash
      ?? null]));
}

export function selectedPlugs(sockets, selections) {
  return sockets.map((socket) => ({ socket,
    plug: socketOptions(socket).find((option) => option.hash === selections[socket.index])
  })).filter(({ plug }) => plug);
}

export function investmentTotals(plugs) {
  const totals = new Map();
  for (const plug of plugs) {
    for (const stat of plug.investment_stats ?? []) {
      if (stat.conditional || !Number.isFinite(stat.value)) continue;
      totals.set(stat.stat_hash, (totals.get(stat.stat_hash) ?? 0) + stat.value);
    }
  }
  return totals;
}

export function interpolate(points, value) {
  const ordered = [...points].sort((a, b) => a.value - b.value);
  if (value <= ordered[0].value) return ordered[0].weight;
  for (let index = 1; index < ordered.length; index++) {
    const left = ordered[index - 1];
    const right = ordered[index];
    if (value <= right.value) {
      if (right.value === left.value) return right.weight;
      const fraction = (value - left.value) / (right.value - left.value);
      return Math.round(left.weight + fraction * (right.weight - left.weight));
    }
  }
  return ordered.at(-1).weight;
}

export function configuredStats(item, sockets, selections) {
  const ready = Array.isArray(item.investment_stats) && !!item.stat_group?.scaled_stats?.length;
  const base = investmentTotals([item]);
  const initial = investmentTotals(selectedPlugs(sockets, initialSelections(sockets)).map(({ plug }) => plug));
  const selected = investmentTotals(selectedPlugs(sockets, selections).map(({ plug }) => plug));
  const scales = new Map((item.stat_group?.scaled_stats ?? []).map((scale) => [scale.stat_hash, scale]));
  return (item.stats ?? []).map((stat) => {
    const delta = (selected.get(stat.hash) ?? 0) - (initial.get(stat.hash) ?? 0);
    if (!ready || !delta) return { ...stat, configured_value: stat.value, change: ready ? 0 : null };
    const scale = scales.get(stat.hash);
    if (!base.has(stat.hash) || !scale?.points || scale.points.length < 2) {
      return { ...stat, configured_value: stat.value, change: null };
    }
    const difference = interpolate(scale.points, base.get(stat.hash) + delta)
      - interpolate(scale.points, base.get(stat.hash));
    const maximum = scale.display_as_numeric ? Infinity : scale.maximum_value;
    const configuredValue = Math.max(0, Math.min(maximum ?? Infinity, stat.value + difference));
    return { ...stat, configured_value: configuredValue, change: configuredValue - stat.value };
  });
}

export function signed(value) {
  return value > 0 ? `+${value}` : String(value);
}
