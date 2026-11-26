<script lang="ts">
  import { cn } from '$lib/utils';
  import { useChart } from './chart-utils.js';

  let {
    context,
    class: className,
    labelKey = '',
    indicator = 'dot'
  }: {
    context: any;
    class?: string;
    labelKey?: string;
    indicator?: 'dot' | 'line' | 'dashed';
  } = $props();

  const chart = useChart();
  const state = $derived(context.tooltip);
  const rows = $derived(state?.series ?? []);
  const title = $derived.by(() => {
    const data = state?.data;
    if (!data) return '';
    if (labelKey && typeof data[labelKey] === 'string') return data[labelKey];
    const firstString = Object.values(data).find((value) => typeof value === 'string');
    return typeof firstString === 'string' ? firstString : '';
  });
</script>

{#if state?.data && rows.length > 0}
  <div
    class={cn(
      'pointer-events-none absolute z-20 grid min-w-[9rem] gap-1.5 rounded-lg border border-app-subtle bg-card px-2.5 py-1.5 text-xs shadow-modal',
      className
    )}
    style={`left:${state.x + 12}px;top:${state.y}px;transform:translateY(-50%);`}
  >
    {#if title}<div class="font-medium">{title}</div>{/if}
    <div class="grid gap-1.5">
      {#each rows as item, index (item.key + index)}
        <div class="flex items-center justify-between gap-3">
          <div class="flex items-center gap-1.5">
            {#if indicator !== 'dashed'}
              <span
                class="shrink-0 rounded-[2px]"
                class:h-2.5={indicator === 'dot'}
                class:w-2.5={indicator === 'dot'}
                class:h-4={indicator === 'line'}
                class:w-1={indicator === 'line'}
                style={`background:${item.color ?? `var(--app-data-${(index % 10) + 1})`};`}
              ></span>
            {/if}
            <span class="text-muted-foreground">
              {chart.config[item.key]?.label ?? item.label ?? item.key}
            </span>
          </div>
          <span class="font-mono font-medium tabular-nums text-foreground">
            {typeof item.value === 'number' ? item.value.toLocaleString('id-ID') : (item.value ?? '—')}
          </span>
        </div>
      {/each}
    </div>
  </div>
{/if}
