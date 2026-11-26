<script lang="ts">
  import type { Snippet } from 'svelte';
  let { title = 'Belum ada data', description = '', action }: { title?: string; description?: string; action?: Snippet } = $props();
</script>

<div class="app-empty-state">
  <div class="app-empty-icon">∅</div>
  <h3 class="font-mono text-sm font-bold uppercase tracking-wide">{title}</h3>
  {#if description}<p class="mx-auto mt-2 max-w-md text-sm text-muted-foreground">{description}</p>{/if}
  {#if action}<div class="mt-4 flex justify-center">{@render action()}</div>{/if}
</div>
