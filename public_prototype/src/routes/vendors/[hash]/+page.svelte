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
  $: vendor = data.vendor;
  $: t = locale === 'es'
    ? { back: 'Volver a vendedores', eyebrow: 'Vendedor observado', unavailable: 'Los datos observados no están disponibles ahora.',
        source: 'Origen', public: 'Fuente pública', account: 'Cuenta vinculada', observed: 'Observado',
        inventory: 'Inventario observado', cost: 'Coste', noCost: 'No registrado', class: 'Clases',
        stale: 'Esta observación es anterior al reset actual.', unconfirmed: 'La observación no confirma por sí sola disponibilidad universal.',
        accountSale: 'Observada con cuenta vinculada' }
    : { back: 'Back to vendors', eyebrow: 'Observed vendor', unavailable: 'Observed data is unavailable now.',
        source: 'Source', public: 'Public source', account: 'Linked account', observed: 'Observed',
        inventory: 'Observed inventory', cost: 'Cost', noCost: 'Not recorded', class: 'Classes',
        stale: 'This observation predates the current reset.', unconfirmed: 'This observation alone does not confirm universal availability.',
        accountSale: 'Observed with linked account' };
  $: date = (value) => formatDetailDate(value, locale);
</script>

<svelte:head><title>{vendor?.name ?? t.eyebrow} | Universo Destiny</title></svelte:head>
<main class="home-detail">
  <a class="home-detail-back" href={`/vendors?lang=${locale}`}>← {t.back}</a>
  {#if data.unavailable}<p class="home-notice">{t.unavailable}</p>
  {:else if vendor}
    <header class="home-detail-hero">
      <p class="section-kicker">{t.eyebrow} / {vendor.hash}</p>
      <div class="home-detail-title">{#if vendor.icon}<img src={vendor.icon} alt="" />{/if}<h1>{vendor.name}</h1></div>
      <p>{t.source}: {vendor.scope === 'public' ? t.public : t.account} · {t.observed}: {date(vendor.observed_at)}</p>
    </header>
    {#if !observationCurrent(vendor, null, now)}<p class="home-notice">{t.stale}</p>{:else if vendor.freshness === 'observed_unconfirmed'}<p class="home-notice">{t.unconfirmed}</p>{/if}
    <section class="home-detail-section"><p class="section-kicker">DESTINY VENDOR / {vendor.hash}</p><h2>{t.inventory} <span>{vendor.sales?.length ?? 0}</span></h2>
      <div class="home-detail-sales">
        {#each vendor.sales ?? [] as sale, index (`${sale.index}-${sale.item_hash}-${index}`)}
          <article class="home-detail-sale">
            <div class="home-detail-sale-head">{#if sale.icon}<img src={sale.icon} alt="" />{/if}<div><strong>{sale.name}</strong><small>{sale.item_hash}</small></div></div>
            <p>{t.cost}: {sale.costs.length ? sale.costs.map((cost) => `${cost.quantity ?? '?'} ${cost.name}`).join(' · ') : t.noCost}</p>
            <p>{t.observed}: {date(sale.observed_at)} | {sale.scope === "public" ? t.public : t.account}</p>
            {#if sale.class_variants?.length}<p>{t.class}: {sale.class_variants.join(', ')}</p>{/if}
            {#if sale.account_observed}<span class="home-detail-origin">{t.accountSale}</span>{/if}
            {#if !observationCurrent(sale, null, now)}<span class="home-detail-origin old">{t.stale}</span>{/if}
          </article>
        {/each}
      </div>
    </section>
  {/if}
</main>
