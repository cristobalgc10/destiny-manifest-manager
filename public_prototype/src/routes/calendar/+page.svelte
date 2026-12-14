<script>
  import Seo from '$lib/Seo.svelte';
  import { monthCells, shiftMonth } from '$lib/calendar-data.js';
  import { formatDetailDate } from '$lib/home-format.js';
  import './calendar.css';
  export let data;
  let selected = '';
  $: locale = data.locale;
  $: cal = data.calendar;
  $: cells = monthCells(data.month);
  $: activeDay = selected && cal?.days?.[selected] ? selected : (new Date().toISOString().slice(0, 7) === data.month ? new Date().toISOString().slice(0, 10) : cells.find(Boolean));
  $: day = cal?.days?.[activeDay];
  $: dayEvents = cal?.events?.filter((row) => row.day === activeDay) ?? [];
  $: monthTitle = new Intl.DateTimeFormat(locale === 'es' ? 'es-ES' : 'en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(`${data.month}-01T12:00:00Z`));
  $: previous = shiftMonth(data.month, -1);
  $: next = shiftMonth(data.month, 1);
  const weekdays = { es: ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'], en: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] };
</script>

<Seo {locale} path="/calendar" query={{ month: data.month }} title={locale === 'es' ? 'Calendario' : 'Calendar'}
  description={locale === 'es' ? 'Calendario de Destiny 2: resets, fechas declaradas y actividades observadas.' : 'Destiny 2 calendar: resets, declared dates and observed activities.'} />
<main class="calendar-page">
  <p class="section-kicker">DESTINY 2 / LIVE ARCHIVE</p>
  <div class="calendar-heading"><div><h1>{locale === 'es' ? 'Calendario' : 'Calendar'}</h1><p>{locale === 'es' ? 'Resets, fechas declaradas y actividades observadas.' : 'Resets, declared dates and observed activities.'}</p></div><div class="calendar-month-nav"><a class:disabled={cal && previous < cal.first_month} href={`/calendar?month=${previous}&lang=${locale}`} aria-label={locale === 'es' ? 'Mes anterior' : 'Previous month'}>←</a><strong>{monthTitle}</strong><a class:disabled={cal && next > cal.last_month} href={`/calendar?month=${next}&lang=${locale}`} aria-label={locale === 'es' ? 'Mes siguiente' : 'Next month'}>→</a></div></div>
  {#if !cal}<p class="calendar-unavailable">{locale === 'es' ? 'El Calendario no está disponible ahora o el mes está fuera del rango.' : 'Calendar unavailable or month out of range.'}</p>
  {:else}<div class="calendar-layout"><div class="calendar-grid" role="grid" aria-label={monthTitle}>
    {#each weekdays[locale] as weekday}<div class="calendar-weekday">{weekday}</div>{/each}
    {#each cells as cell}
      {#if cell}
        {@const state = cal.days[cell]}
        {@const events = cal.events.filter((row) => row.day === cell)}
        <button type="button" class:active={activeDay === cell} class:observed={state?.status === 'observed'} class="calendar-cell" on:click={() => selected = cell} aria-label={`${cell}: ${events.length} ${locale === 'es' ? 'eventos' : 'events'}`}>
          <strong>{Number(cell.slice(-2))}</strong><small>{events.some((event) => event.kind === 'weekly_reset') ? (locale === 'es' ? 'Semanal' : 'Weekly') : (locale === 'es' ? 'Diario' : 'Daily')}</small>
          {#if state?.status === 'observed'}<span class="calendar-dot"></span>{/if}
          {#if events.some((event) => event.kind.startsWith('activity'))}<em>{locale === 'es' ? 'Fecha declarada' : 'Declared date'}</em>{/if}
        </button>
      {:else}<div class="calendar-cell empty" aria-hidden="true"></div>{/if}
    {/each}
  </div><aside class="calendar-day-panel"><p class="section-kicker">{activeDay} / {locale === 'es' ? 'DETALLE' : 'DETAIL'}</p><h2>{new Intl.DateTimeFormat(locale === 'es' ? 'es-ES' : 'en-GB', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }).format(new Date(`${activeDay}T12:00:00Z`))}</h2>
    <div class="calendar-day-events">{#each dayEvents as event}<p><strong>{event.kind === 'daily_reset' ? (locale === 'es' ? 'Reset diario' : 'Daily reset') : event.kind === 'weekly_reset' ? (locale === 'es' ? 'Reset semanal' : 'Weekly reset') : event.name}</strong><small>{formatDetailDate(event.at, locale)} · {event.kind.startsWith('activity') ? (locale === 'es' ? 'Bungie declaró esta fecha' : 'Date declared by Bungie') : '17:00 UTC'}</small>{#if event.hash}<a href={`/activities/${event.hash}?lang=${locale}`}>{locale === 'es' ? 'Ver actividad' : 'View activity'} ↗</a>{/if}</p>{/each}</div>
    <h3>{locale === 'es' ? 'Actividades observadas' : 'Observed activities'}</h3>
    {#if day?.status === 'observed'}<small class="calendar-provenance">{locale === 'es' ? 'Captura' : 'Capture'}: {formatDetailDate(day.observed_at, locale)} · {day.freshness}</small>{#each day.activities as activity}<a class="calendar-activity" href={`/activities/${activity.hash}?day=${activeDay}&lang=${locale}`}>{activity.name} <span>↗</span></a>{:else}<p>{locale === 'es' ? 'Sin hitos en esta captura.' : 'No milestones in this capture.'}</p>{/each}
    {:else if day?.status === 'missing'}<p>{locale === 'es' ? 'Sin captura este día.' : 'No capture for this day.'}</p>
    {:else}<p>{locale === 'es' ? 'Sin observación futura. Las fechas aún pueden cambiar.' : 'No future observation. Dates may change.'}</p>{/if}
  </aside></div>{/if}
</main>
