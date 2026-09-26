// Preview from Manifest investmentStats and the item's stat group. Game-side effects can differ.
export function previewStats(item, plugs) {
  const investment = { ...item.baseInvestment };
  for (const plug of plugs) {
    for (const [hash, change] of Object.entries(plug.stats)) {
      investment[hash] = (investment[hash] ?? 0) + change;
    }
  }

  return Object.fromEntries(Object.entries(investment).map(([hash, value]) => {
    const curve = item.statCurves?.[hash];
    if (!curve) return [hash, Math.max(0, Math.min(100, value))];
    if (value <= curve[0][0]) return [hash, curve[0][1]];
    for (let i = 1; i < curve.length; i += 1) {
      const [end, endValue] = curve[i];
      if (value <= end) {
        const [start, startValue] = curve[i - 1];
        return [hash, Math.round(startValue + (endValue - startValue) * (value - start) / (end - start))];
      }
    }
    return [hash, curve.at(-1)[1]];
  }));
}
