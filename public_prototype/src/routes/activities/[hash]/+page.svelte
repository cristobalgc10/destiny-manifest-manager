<script>
  import Seo from '$lib/Seo.svelte';
  import { onMount } from 'svelte';
  import { observationCurrent } from '$lib/home.js';
  import { formatDetailDate } from '$lib/home-format.js';
  import '../../home.css';
  import '../../detail.css';
  export let data;
  let now = new Date();
  onMount(() => {
    const interval = setInterval(() => now = new Date(), 30_000);
    return () => clearInterval(interval);
  });
  $: locale = data.locale;
  $: activity = data.activity;
  $: isDefinition = activity?.scope === 'definition';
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

<Seo {locale} path={`/activities/${activity?.hash ?? ''}`} title={activity?.name ?? t.eyebrow} image={activity?.image || activity?.icon}
  description={[activity?.name, locale === 'es' ? 'Actividad de Destiny 2 observada: fechas declaradas, recompensas y modificadores.' : 'Observed Destiny 2 activity: declared dates, rewards and modifiers.'].filter(Boolean).join(' · ')} />
<main class="home-detail">
  <a class="home-detail-back" href={`/activities?lang=${locale}`}>← {t.back}</a>
  {#if data.unavailable}<p class="home-notice">{t.unavailable}</p>
  {:else if activity}
    <header class="home-detail-hero rich-activity-hero" style:background-image={activity.image ? `linear-gradient(90deg, #07171ff2 5%, #07171fc2 55%, #07171f55), url('${activity.image}')` : ''}>
      <p class="section-kicker">{isDefinition ? (locale === 'es' ? 'Definición del Manifest' : 'Manifest definition') : t.eyebrow} / {activity.hash}</p>
      <div class="home-detail-title">{#if activity.icon}<img src={activity.icon} alt="" />{/if}<h1>{activity.name}</h1></div>
      {#if isDefinition}<p>Manifest #{activity.manifest_capture_id} · {locale === 'es' ? 'Rotación actual no comprobada' : 'Current rotation unverified'}</p>
      {:else}<p>{t.source}: {activity.scope === 'public' ? t.public : t.account} · {t.observed}: {date(activity.observed_at)}</p>{/if}
    </header>
    {#if !isDefinition && !observationCurrent(activity, null, now)}<p class="home-notice">{t.stale}</p>{:else if !isDefinition && activity.freshness === 'observed_unconfirmed'}<p class="home-notice">{t.unconfirmed}</p>{/if}
    {#if !isDefinition}
    <div class="home-detail-grid">
      <section><span>{t.start}</span><strong>{date(activity.start_date)}</strong></section>
      <section><span>{t.end}</span><strong>{date(activity.end_date)}</strong></section>
      <section><span>{t.variants}</span><strong>{activity.class_variants?.length ? activity.class_variants.join(', ') : t.unknown}</strong></section>
    </div>
    {#if activity.activity_hashes?.length}<section class="home-detail-section"><p class="section-kicker">DESTINY ACTIVITY DEFINITION</p><h2>{t.references}</h2><p>{activity.activity_hashes.join(' · ')}</p></section>{/if}
    {#if activity.visible_rewards?.length}<section class="home-detail-section"><p class="section-kicker">{locale === 'es' ? 'RECOMPENSAS VISIBLES / CUENTA VINCULADA' : 'VISIBLE REWARDS / LINKED ACCOUNT'}</p><h2>{locale === 'es' ? 'Recompensas observadas' : 'Observed rewards'}</h2><div class="rich-rewards">{#each activity.visible_rewards as reward}<a href={`/items/${reward.item_hash}?lang=${locale}`}>{#if reward.icon}<img src={reward.icon} alt="" />{/if}<span>{reward.name}</span></a>{/each}</div></section>{/if}
    {#if activity.modifiers?.length}<section class="home-detail-section"><p class="section-kicker">DESTINY ACTIVITY MODIFIERS</p><h2>{locale === 'es' ? 'Modificadores observados' : 'Observed modifiers'}</h2><div class="rich-modifiers">{#each activity.modifiers as modifier}<span>{#if modifier.icon}<img src={modifier.icon} alt="" />{/if}{modifier.name}</span>{/each}</div></section>{/if}
    {/if}
  {/if}
</main>
