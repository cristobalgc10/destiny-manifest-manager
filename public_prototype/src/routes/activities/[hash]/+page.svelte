<script>
  import { onMount } from 'svelte';
  import { observationCurrent } from '$lib/home.js';
  import { formatDetailDate } from '$lib/home-format.js';
  import '../../home.css';
  export let data;
  let now = new Date();
  onMount(() => {
    const interval = setInterval(() => now = new Date(), 30_000);
    return () => clearInterval(interval);
  });
  $: locale = data.locale;
  $: activity = data.activity;
  $: t = locale === 'es'
    ? { back: 'Volver a actividades', eyebrow: 'Actividad observada', unavailable: 'Los datos observados no están disponibles ahora.',
        source: 'Origen', public: 'Fuente pública', account: 'Cuenta vinculada', observed: 'Observado',
        start: 'Inicio declarado', end: 'Fin declarado', variants: 'Clases', references: 'Actividades relacionadas',
        unknown: 'No declarado', stale: 'Esta observación es anterior al reset actual.',
        unconfirmed: 'La observación no confirma por sí sola la rotación actual.' }
    : { back: 'Back to activities', eyebrow: 'Observed activity', unavailable: 'Observed data is unavailable now.',
        source: 'Source', public: 'Public source', account: 'Linked account', observed: 'Observed',
        start: 'Declared start', end: 'Declared end', variants: 'Classes', references: 'Related activities',
        unknown: 'Not declared', stale: 'This observation predates the current reset.',
        unconfirmed: 'This observation alone does not confirm the current rotation.' };
  $: date = (value) => value ? formatDetailDate(value, locale) : t.unknown;
</script>

<svelte:head><title>{activity?.name ?? t.eyebrow} | Universo Destiny</title></svelte:head>
<main class="home-detail">
  <a class="home-detail-back" href={`/activities?lang=${locale}`}>← {t.back}</a>
  {#if data.unavailable}<p class="home-notice">{t.unavailable}</p>
  {:else if activity}
    <header class="home-detail-hero">
      <p class="section-kicker">{t.eyebrow} / {activity.hash}</p>
      <div class="home-detail-title">{#if activity.icon}<img src={activity.icon} alt="" />{/if}<h1>{activity.name}</h1></div>
      <p>{t.source}: {activity.scope === 'public' ? t.public : t.account} · {t.observed}: {date(activity.observed_at)}</p>
    </header>
    {#if !observationCurrent(activity, null, now)}<p class="home-notice">{t.stale}</p>{:else if activity.freshness === 'observed_unconfirmed'}<p class="home-notice">{t.unconfirmed}</p>{/if}
    <div class="home-detail-grid">
      <section><span>{t.start}</span><strong>{date(activity.start_date)}</strong></section>
      <section><span>{t.end}</span><strong>{date(activity.end_date)}</strong></section>
      <section><span>{t.variants}</span><strong>{activity.class_variants?.length ? activity.class_variants.join(', ') : t.unknown}</strong></section>
    </div>
    {#if activity.activity_hashes?.length}<section class="home-detail-section"><p class="section-kicker">DESTINY ACTIVITY DEFINITION</p><h2>{t.references}</h2><p>{activity.activity_hashes.join(' · ')}</p></section>{/if}
  {/if}
</main>
