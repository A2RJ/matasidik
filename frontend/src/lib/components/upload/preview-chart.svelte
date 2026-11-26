<script lang="ts">
  import { BarChart } from 'layerchart';
  import * as Chart from '$lib/components/ui/chart/index.js';
  import type { PreviewGroup } from '$lib/upload/template-preview';
  import { formatNumber } from '$lib/utils';

  let { groups = [] }: { groups?: PreviewGroup[] } = $props();

  const chartConfig = {
    value: { label: 'Nilai agregat', color: 'var(--app-data-1)' }
  } satisfies Chart.ChartConfig;

  const chartData = $derived(
    groups.map((group) => ({
      label: group.labelKode,
      value: group.value ?? 0,
      nama: group.labelNama,
      satuan: group.satuan
    }))
  );

  const chartSeries = [{ key: 'value', label: 'Nilai agregat', color: 'var(--app-data-1)' }];
</script>

{#if groups.length === 0}
  <div class="border-app border-dashed bg-muted p-8 text-center font-mono text-xs text-muted-foreground">
    Belum ada grup IKU yang dapat digambarkan.
  </div>
{:else}
  <Chart.Container config={chartConfig} class="w-full" style="height:280px">
    <BarChart
      data={chartData}
      x="label"
      axis
      grid
      legend={false}
      bandPadding={0.25}
      series={chartSeries}
    >
      {#snippet tooltip({ context })}
        <Chart.Tooltip {context} labelKey="label" />
      {/snippet}
    </BarChart>
  </Chart.Container>
  <div class="mt-2 font-mono text-[9px] text-muted-foreground">
    Nilai agregat per IKU/tahun. Angka kosong tidak digambar sebagai nol.
  </div>
{/if}
