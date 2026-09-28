<script>
  import { sourcePresentation, sourceHref } from './item-detail.js';

  export let sources = [];
  export let locale = 'es';

  $: vendors = sources.filter((source) => source.type === 'observed_vendor' || source.type === 'manifest_vendor_catalog');
  $: activities = sources.filter((source) => source.type === 'observed_activity_reward' || source.type === 'manifest_activity_reward');
  $: hints = sources.filter((source) => source.type === 'collectible_hint');

  const copy = {
    es: { title: 'Dónde conseguirlo', kicker: 'MANIFEST + OBSERVACIONES', vendors: 'Vendedores', activities: 'Actividades', hints: 'Otras pistas',
      empty: 'No tenemos una fuente comprobada para este objeto.', observed: 'Observado',
      account: 'Cuenta vinculada', public: 'Fuente pública', classes: ['Titán', 'Cazador', 'Hechicero'],
      quantity: 'Cantidad', offer: 'Oferta', catalog: 'Índice de catálogo' },
    en: { title: 'Where to get it', kicker: 'MANIFEST + OBSERVATIONS', vendors: 'Vendors', activities: 'Activities', hints: 'Other hints',
      empty: 'No verified source for this item yet.', observed: 'Observed',
      account: 'Linked account', public: 'Public source', classes: ['Titan', 'Hunter', 'Warlock'],
      quantity: 'Quantity', offer: 'Offer', catalog: 'Catalog index' }
  };
  $: t = copy[locale] ?? copy.es;
</script>

<section id="sources" class="item-sources item-panel" aria-labelledby="sources-title">
  <div class="item-panel-heading"><div><p class="item-kicker">01 / {t.kicker}</p><h2 id="sources-title">{t.title}</h2></div><span>{sources.length}</span></div>
  {#if !sources.length}
    <p class="item-empty">{t.empty}</p>
  {:else}
    <div class="item-source-groups">
      {#each [[t.vendors, vendors], [t.activities, activities], [t.hints, hints]] as [heading, group]}
        {#if group.length}
          <div class="item-source-group">
            <h3>{heading}</h3>
            <div class="item-source-grid">
              {#each group as source}
                <article class="item-source-card" class:observed={source.type.startsWith('observed_')}>
                  <span class="item-source-certainty">{sourcePresentation(source, locale)}</span>
                  {#if source.url}<a href={sourceHref(source, locale)}>{source.name} ↗</a>
                  {:else}<strong>{source.name || source.text}</strong>{/if}
                  {#if source.type === 'observed_vendor' || source.type === 'observed_activity_reward'}
                    <div class="item-source-meta">
                      {#if source.observed_at}<span>{t.observed}: <time datetime={source.observed_at}>{new Date(source.observed_at).toLocaleString(locale === 'es' ? 'es-ES' : 'en-US', { timeZone: 'Europe/Madrid', dateStyle: 'medium', timeStyle: 'short' })}</time></span>{/if}
                      {#if source.source_scope}<span>{source.source_scope === 'account' ? t.account : t.public}</span>{/if}
                      {#if source.class_variants?.length}<span>{source.class_variants.map((value) => t.classes[value] ?? value).join(' · ')}</span>{/if}
                      {#if source.type === 'observed_vendor'}
                        {#if source.quantity != null}<span>{t.quantity}: {source.quantity}</span>{/if}
                        {#if source.index != null}<span>{t.offer} #{source.index}</span>{/if}
                        {#if source.vendor_item_index != null}<span>{t.catalog}: {source.vendor_item_index}</span>{/if}
                      {/if}
                    </div>
                  {/if}
                  {#if source.costs?.length}
                    <div class="item-costs" aria-label={locale === 'es' ? 'Costes' : 'Costs'}>
                      {#each source.costs as cost}<span>{#if cost.icon}<img src={cost.icon} alt="" loading="lazy" />{/if}{cost.quantity} {cost.name}</span>{/each}
                    </div>
                  {/if}
                </article>
              {/each}
            </div>
          </div>
        {/if}
      {/each}
    </div>
  {/if}
</section>
