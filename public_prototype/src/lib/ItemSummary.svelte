<script>
  import { gameImage } from './catalog.js';

  export let item;
  export let locale;
  export let label;
  export let subtitle = null;
</script>

<div class="item-summary">
  <span class="item-summary-icon"><img src={gameImage(item.icon)} alt="" /></span>
  <span class="item-summary-content">
    <small>{label}</small>
    <strong>{item.name[locale]}</strong>
    {#if subtitle}<span>{subtitle}</span>{/if}
  </span>
  <span class="item-summary-hash">#{item.hash}</span>
</div>
