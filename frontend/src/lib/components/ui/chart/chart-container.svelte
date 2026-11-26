<script lang="ts">
  import { cn } from '$lib/utils';
  import type { Snippet } from 'svelte';
  import { setChartContext, type ChartConfig } from './chart-utils.js';

  let {
    class: className,
    children,
    config,
    style = ''
  }: {
    class?: string;
    children?: Snippet;
    config: ChartConfig;
    style?: string;
  } = $props();

  setChartContext({
    get config() {
      return config;
    }
  });
</script>

<div
  data-slot="chart"
  class={cn(
    'relative flex w-full justify-center overflow-visible text-xs',
    '[&_.lc-highlight-point]:stroke-transparent',
    '[&_.lc-line]:stroke-[color:var(--app-border)]',
    '[&_.lc-highlight-line]:stroke-0',
    '[&_.lc-area-path]:opacity-100 [&_.lc-highlight-line]:opacity-100 [&_.lc-highlight-point]:opacity-100 [&_.lc-spline-path]:opacity-100 [&_.lc-text]:text-xs [&_.lc-text-svg]:overflow-visible',
    '[&_.lc-axis-tick]:stroke-0',
    '[&_.lc-rule-x-line:not(.lc-grid-x-rule)]:stroke-0 [&_.lc-rule-y-line:not(.lc-grid-y-rule)]:stroke-0',
    '[&_.lc-grid-x-radial-line]:stroke-[color:var(--app-border)] [&_.lc-grid-x-radial-circle]:stroke-[color:var(--app-border)]',
    '[&_.lc-grid-y-radial-line]:stroke-[color:var(--app-border)] [&_.lc-grid-y-radial-circle]:stroke-[color:var(--app-border)]',
    '[&_.lc-legend-swatch-button]:items-center [&_.lc-legend-swatch-button]:gap-1.5',
    '[&_.lc-legend-swatch-group]:items-center [&_.lc-legend-swatch-group]:gap-4',
    '[&_.lc-legend-swatch]:h-2.5 [&_.lc-legend-swatch]:w-2.5 [&_.lc-legend-swatch]:rounded-[2px]',
    '[&_.lc-labels-text:not([fill])]:fill-[color:var(--app-text)] [&_text]:stroke-transparent',
    '[&_.lc-axis-tick-label]:fill-[color:var(--app-text-muted)] [&_.lc-axis-tick-label]:font-normal',
    '[&_.lc-tooltip-rects-g]:fill-transparent',
    '[&_.lc-layout-svg-g]:fill-transparent',
    '[&_.lc-root-container]:h-full [&_.lc-root-container]:w-full',
    className
  )}
  {style}
>
  {@render children?.()}
</div>
