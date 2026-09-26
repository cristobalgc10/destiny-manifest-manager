<script>
  export let kind;
</script>

<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
  {#if kind === 'history'}
    <path d="M3 12a9 9 0 1 0 2.64-6.36L3 8" /><path d="M3 3v5h5" /><path d="M12 7v5l3 2" />
  {:else if kind === 'refresh'}
    <path d="M20 7a9 9 0 0 0-15-2L3 7" /><path d="M3 3v4h4" /><path d="M4 17a9 9 0 0 0 15 2l2-2" /><path d="M17 17h4v4" />
  {:else if kind === 'pin'}
    <path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z" /><circle cx="12" cy="10" r="2" />
  {/if}
</svg>
