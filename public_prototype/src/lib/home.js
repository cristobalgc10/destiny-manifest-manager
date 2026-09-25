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

function weekendWindow(now) {
  const day = now.getUTCDay();
  const afterReset = now.getUTCHours() >= 17;
  return (day === 5 && afterReset) || day === 6 || day === 0 || day === 1 || (day === 2 && !afterReset);
}

export function selectHome(data, now) {
  const vendors = data?.vendors ?? [];
  const available = vendors.filter((vendor) => vendor.enabled === true && vendor.sales?.length);
  const xur = available.find((vendor) => vendor.hash === WEEKEND_XUR && observationCurrent(vendor, data, now) &&
    vendor.sales.some((sale) => observationCurrent(sale, data, now)));
  const ranked = [...available].sort((a, b) => {
    const rankA = VENDOR_PRIORITY.indexOf(a.hash);
    const rankB = VENDOR_PRIORITY.indexOf(b.hash);
    return (rankA < 0 ? VENDOR_PRIORITY.length : rankA) -
      (rankB < 0 ? VENDOR_PRIORITY.length : rankB) || a.hash.localeCompare(b.hash);
  });
  const featuredVendor = weekendWindow(now) && xur ? xur : ranked[0] ?? null;
  const activities = data?.activities ?? [];
  const featuredActivities = activities.filter((row) => row.source === 'milestones' && row.end_date &&
    new Date(row.end_date) > now).sort((a, b) =>
    new Date(a.end_date) - new Date(b.end_date) || a.hash.localeCompare(b.hash)).slice(0, 3);
  return {
    featuredVendor,
    featuredActivities,
    moreVendors: ranked.filter((row) => row !== featuredVendor).slice(0, 4),
    moreActivities: activities.filter((row) => !featuredActivities.includes(row)).slice(0, 4),
    sources: data?.sources ?? []
  };
}
