<script>
  import { groupVendorSales } from './vendor-detail.js';
  export let sales = [];
  export let locale = 'es';
  $: groups = groupVendorSales(sales, locale);
  $: es = locale === 'es';
</script>

{#if sales.length === 0}
  <p class="vendor-empty">{es ? 'Sin ofertas observadas en esta captura.' : 'No offers observed in this capture.'}</p>
{/if}
{#each groups as category (category.key)}
  <section class="vendor-category">
    <h3>{category.name}</h3>
    {#each category.groups as group (String(group.classType))}
      {#if group.name}<h4>{group.name}</h4>{/if}
      <div class="vendor-offers">
        {#each group.sales as sale, index (`${sale.index}-${sale.item_hash}-${index}`)}
          <article class="vendor-offer">
            <a class="vendor-offer-main" href={`/items/${sale.item_hash}?lang=${locale}`}>
              {#if sale.icon}<img src={sale.icon} alt="" loading="lazy" />{:else}<span class="vendor-offer-image" aria-hidden="true"></span>{/if}
              <span class="vendor-offer-text"><strong>{sale.name}</strong><small>{sale.item_type || (es ? 'Tipo no registrado' : 'Type not recorded')}{sale.tier ? ` · ${sale.tier}` : ''}</small>{#if sale.quantity != null}<small>{es ? 'Cantidad' : 'Quantity'}: {sale.quantity}</small>{/if}</span>
            </a>
            <div class="vendor-offer-costs" aria-label={es ? 'Costes' : 'Costs'}>
              {#if sale.costs?.length}
                {#each sale.costs as cost, costIndex (`${cost.item_hash}-${costIndex}`)}
                  <span class="vendor-cost" class:vendor-cost-coin={cost.item_hash === '800069450'} title={`${cost.quantity ?? (es ? 'No registrado' : 'Not recorded')} ${cost.name}`} aria-label={`${cost.quantity ?? (es ? 'No registrado' : 'Not recorded')} ${cost.name}`}><strong>{cost.quantity ?? (es ? 'No registrado' : 'Not recorded')}</strong>{#if cost.icon}<img src={cost.icon} alt="" loading="lazy" />{:else}<small>{cost.name}</small>{/if}</span>
                {/each}
              {:else}<span class="vendor-cost-unknown">{es ? 'Coste no registrado' : 'Cost not recorded'}</span>{/if}
            </div>
            {#if sale.origins?.length}
              <details class="vendor-offer-origins"><summary>{es ? 'Procedencia' : 'Sources'} · {sale.origins.length}</summary>
                {#each sale.origins as origin}<p>{origin.scope === 'account' ? (es ? 'Cuenta vinculada' : 'Linked account') : (es ? 'Fuente pública' : 'Public source')} · {origin.source}{origin.class_type != null ? ` / ${origin.class_type}` : ''}</p>{/each}
              </details>
            {/if}
          </article>
        {/each}
      </div>
    {/each}
  </section>
{/each}
