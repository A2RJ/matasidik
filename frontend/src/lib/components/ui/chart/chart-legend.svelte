<script lang="ts">
  import { cn } from '$lib/utils';
  import type { ChartConfig } from './chart-utils.js';

  let {
    config,
    class: className
  }: {
    config: ChartConfig;
    class?: string;
  } = $props();

  const items = $derived(Object.entries(config).filter(([, item]) => item.label || item.color));
</script>

<div class={cn('flex flex-wrap gap-x-3 gap-y-1.5 text-[9px] text-muted-foreground', className)}>
  {#each items as [key, item] (key)}
    <span class="inline-flex items-center gap-1.5">
      <span
        class="h-2.5 w-2.5 shrink-0 rounded-[2px] border border-app-subtle"
        style={`background:${item.color ?? 'var(--app-data-1)'};`}
      ></span>
      <span>{item.label ?? key}</span>
    </span>
  {/each}
</div>
