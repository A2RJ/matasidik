<script lang="ts">
  import { BarChart } from 'layerchart';
  import * as Chart from '$lib/components/ui/chart/index.js';
  import type { ChartFaskes, ChartSeries } from '$lib/types';

  let {
    faskes = [],
    series = [],
    height = 340
  }: { faskes?: ChartFaskes[]; series?: ChartSeries[]; height?: number } = $props();

  const chartConfig = $derived.by(() => {
    const config: Chart.ChartConfig = {};
    for (const [index, item] of series.entries()) {
      config[item.kode] = {
        label: `${item.kode} · ${item.nama}`,
        color: `var(--app-data-${(index % 10) + 1})`
      };
    }
    return config;
  });

  const chartSeries = $derived(
    series.map((item, index) => ({
      key: item.kode,
      label: `${item.kode} · ${item.nama}`,
      color: `var(--app-data-${(index % 10) + 1})`
    }))
  );

  const chartData = $derived(
    faskes.map((faskesItem, index) => {
      const row: Record<string, string | number | null> = { faskes: faskesItem.nama };
      for (const item of series) {
        row[item.kode] = item.values[index] ?? null;
      }
      return row;
    })
  );

  let hasData = $derived(series.some((item) => item.values.some((value) => value !== null && value !== undefined)));
</script>

{#if faskes.length === 0 || series.length === 0 || !hasData}
  <div class="border-app border-dashed bg-muted p-8 text-center font-mono text-xs text-muted-foreground">
    Belum ada nilai IKU per puskesmas pada periode ini.
  </div>
{:else}
  <Chart.Container config={chartConfig} class="w-full" style={`height:${height}px`}>
    <BarChart
      data={chartData}
      x="faskes"
      axis
      grid
      legend={false}
      seriesLayout="group"
      bandPadding={0.2}
      groupPadding={0.05}
      series={chartSeries}
      props={{
        xAxis: {
          format: (value: string) => value
        }
      }}
    >
      {#snippet tooltip({ context })}
        <Chart.Tooltip {context} labelKey="faskes" indicator="dot" />
      {/snippet}
    </BarChart>
  </Chart.Container>
  <Chart.Legend config={chartConfig} class="mt-2 max-h-24 overflow-y-auto border-t border-app-subtle pt-2" />
{/if}
