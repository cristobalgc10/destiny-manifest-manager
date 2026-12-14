const WEEKEND_XUR = '2190858386';
const VENDOR_PRIORITY = ['307884248', '69482069', '1990023985'];

function resetDay(now) {
  const day = new Date(now);
  if (day.getUTCHours() < 17) day.setUTCDate(day.getUTCDate() - 1);
  return day.toISOString().slice(0, 10);
}

export function observationCurrent(row, home, now) {
  const observedDay = row?.reset_day ?? home?.reset_day ??
    (row?.observed_at ? resetDay(new Date(row.observed_at)) : null);
  return row?.current_cycle === true && (!observedDay || observedDay === resetDay(now));
}

export function nextResets(now) {
  const daily = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), 17));
  if (daily <= now) daily.setUTCDate(daily.getUTCDate() + 1);
  const weekly = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), 17));
  weekly.setUTCDate(weekly.getUTCDate() + (2 - weekly.getUTCDay() + 7) % 7);
  if (weekly <= now) weekly.setUTCDate(weekly.getUTCDate() + 7);
  return { daily, weekly };
}

export function formatCountdown(target, now = new Date()) {
  const seconds = Math.max(0, Math.ceil((target - now) / 1000));
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor(seconds % 86400 / 3600);
  const minutes = Math.floor(seconds % 3600 / 60);
  const remaining = seconds % 60;
  return `${days ? `${days}d ` : ''}${String(hours).padStart(2, '0')}h ${String(minutes).padStart(2, '0')}m ${String(remaining).padStart(2, '0')}s`;
}

export function filterHomeActivities(rows, period = 'Ahora', mode = 'all', now = new Date()) {
  const today = resetDay(now);
  const dailyStart = new Date(`${today}T17:00:00Z`);
  const weeklyStart = new Date(dailyStart);
  weeklyStart.setUTCDate(weeklyStart.getUTCDate() - (weeklyStart.getUTCDay() - 2 + 7) % 7);
  return rows.filter((row) => {
    if (mode !== 'all' && row.mode !== mode) return false;
    if (period === 'Todo') return true;
    const date = row.reset_day || (row.observed_at ? resetDay(new Date(row.observed_at)) : null);
    if (period === 'Hoy') return date === today;
    if (period === 'Esta semana') return !!date && new Date(`${date}T17:00:00Z`) >= weeklyStart;
    return row.current_cycle === true && (!date || date === today);
  });
}

function weekendWindow(now) {
  const day = now.getUTCDay();
  const afterReset = now.getUTCHours() >= 17;
  return (day === 5 && afterReset) || day === 6 || day === 0 || day === 1 || (day === 2 && !afterReset);
}

export function selectHome(data, now, filters = { period: 'Todo', mode: 'all' }) {
  const vendors = data?.vendors ?? [];
  const available = vendors.filter((vendor) => vendor.enabled === true && vendor.availability?.status !== 'unavailable' && vendor.sales?.length);
  const xur = available.find((vendor) => vendor.hash === WEEKEND_XUR && observationCurrent(vendor, data, now) &&
    vendor.sales.some((sale) => observationCurrent(sale, data, now)));
  const ranked = [...available].sort((a, b) => {
    const rankA = VENDOR_PRIORITY.indexOf(a.hash);
    const rankB = VENDOR_PRIORITY.indexOf(b.hash);
    return (rankA < 0 ? VENDOR_PRIORITY.length : rankA) -
      (rankB < 0 ? VENDOR_PRIORITY.length : rankB) || a.hash.localeCompare(b.hash);
  });
  const featuredVendor = weekendWindow(now) && xur ? xur : ranked[0] ?? null;
  const activities = filterHomeActivities(data?.activities ?? [], filters.period, filters.mode, now);
  const featuredActivities = activities.filter((row) => row.source === 'milestones' && row.end_date &&
    new Date(row.end_date) > now).sort((a, b) =>
    new Date(a.end_date) - new Date(b.end_date) || a.hash.localeCompare(b.hash)).slice(0, 3);
  const editorial = featuredActivities[0] ?? activities.find((row) => row.source === 'milestones') ?? null;
  const heroActivity = featuredActivities.find((row) => row !== editorial) ??
    activities.find((row) => row !== editorial) ?? null;
  return {
    featuredVendor,
    featuredActivities,
    editorial,
    heroActivity,
    rotationActivities: activities.filter((row) => row !== editorial && row !== heroActivity).slice(0, 4),
    towerVendors: ranked.filter((row) => row !== featuredVendor).slice(0, 3),
    moreVendors: ranked.filter((row) => row !== featuredVendor).slice(0, 4),
    moreActivities: activities.filter((row) => !featuredActivities.includes(row)).slice(0, 4),
    sources: data?.sources ?? []
  };
}
