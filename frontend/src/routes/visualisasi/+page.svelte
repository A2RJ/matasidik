<script lang="ts">
  import { api } from '$lib/api/client';
  import { bootstrap, periods, selectedPeriod } from '$lib/stores/session';
  import PageHeader from '$lib/components/ui/page-header.svelte';
  import Card from '$lib/components/ui/card/card.svelte';
  import CardContent from '$lib/components/ui/card/card-content.svelte';
  import Select from '$lib/components/ui/select.svelte';
  import Badge from '$lib/components/ui/badge.svelte';
  import EmptyState from '$lib/components/ui/empty-state.svelte';
  import Spinner from '$lib/components/ui/spinner.svelte';
  import MultiBarChart from '$lib/components/dashboard/multi-bar-chart.svelte';
  import PeriodFilter from '$lib/components/dashboard/period-filter.svelte';
  import { BarChart } from 'layerchart';
  import * as Chart from '$lib/components/ui/chart/index.js';
  import { formatNumber } from '$lib/utils';
  import type { DashboardCategoryResult, DashboardItem, IKUChart, MonthlySPMReport } from '$lib/types';

  let chart = $state<IKUChart | null>(null);
  let category = $state<DashboardCategoryResult | null>(null);
  let monthly = $state<MonthlySPMReport | null>(null);
  let trendKode = $state('');
  let loading = $state(true);
  let error = $state('');
  let filterFaskes = $state('');
  let filterWilayah = $state('');

  let faskesOptions = $derived(($bootstrap?.faskes ?? []).map((f) => ({ value: f.id, label: f.nama })));
  let wilayahOptions = $derived(
    [...($bootstrap?.wilayah ?? [])]
      .sort((a, b) => a.level.localeCompare(b.level) || a.nama.localeCompare(b.nama))
      .map((w) => ({
        value: `${w.level.toUpperCase()}|${w.id}`,
        label: `${w.level === 'kabupaten' ? 'Kab.' : w.level === 'kecamatan' ? 'Kec.' : 'Desa'} ${w.nama}`
      }))
  );
  let scopeType = $derived(filterWilayah ? filterWilayah.split('|')[0] : '');
  let scopeID = $derived(filterWilayah ? filterWilayah.split('|')[1] : '');
  let bars = $derived(
    [...(category?.items ?? [])]
      .filter((item) => item.value !== null && item.value !== undefined)
      .sort((a, b) => (b.value ?? 0) - (a.value ?? 0))
      .slice(0, 18)
  );
  let trendOptions = $derived((monthly?.rows ?? []).map((row) => ({ value: row.kode, label: `${row.kode} · ${row.indikator}` })));
  let trendRow = $derived(monthly?.rows.find((row) => row.kode === trendKode) ?? monthly?.rows[0]);
  const monthShort = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];

  const rankingConfig = {
    value: { label: 'Nilai', color: 'var(--app-data-1)' }
  } satisfies Chart.ChartConfig;
  const rankingSeries = [{ key: 'value', label: 'Nilai', color: 'var(--app-data-1)' }];
  let rankingData = $derived(
    bars.map((item) => ({ label: item.kode, value: item.value ?? 0, nama: item.indikator, status: item.display_status }))
  );

  const trendConfig = {
    value: { label: 'Numerator bulanan', color: 'var(--app-data-2)' }
  } satisfies Chart.ChartConfig;
  const trendSeries = [{ key: 'value', label: 'Numerator bulanan', color: 'var(--app-data-2)' }];
  let trendData = $derived(
    (trendRow?.months ?? []).map((cell, index) => ({
      bulan: monthShort[index],
      value: cell.status === 'NO_DATA' ? null : (cell.numerator ?? 0),
      status: cell.status
    }))
  );

  async function load() {
    if (!$selectedPeriod) return;
    loading = true;
    error = '';
    try {
      const year = $periods.find((period) => period.id === $selectedPeriod)?.tahun ?? new Date().getFullYear();
      const [chartData, categoryData, monthlyData] = await Promise.all([
        api.ikuByFaskes({
          periode: $selectedPeriod,
          faskes_id: filterWilayah ? undefined : filterFaskes || undefined
        }),
        api.dashboardCategory('ALL', {
          periode: $selectedPeriod,
          faskes_id: filterWilayah ? undefined : filterFaskes || undefined,
          scope_type: filterWilayah ? scopeType : undefined,
          scope_id: filterWilayah ? scopeID : undefined
        }),
        api.spmMonthly(year, {
          scope_type: filterWilayah ? scopeType : undefined,
          scope_id: filterWilayah ? scopeID : undefined,
          faskes_id: filterWilayah ? undefined : filterFaskes || undefined
        })
      ]);
      chart = chartData;
      category = categoryData;
      monthly = monthlyData;
      if (!monthlyData.rows.some((row) => row.kode === trendKode)) {
        trendKode = monthlyData.rows[0]?.kode ?? '';
      }
    } catch (err) {
      error = err instanceof Error ? err.message : 'Gagal memuat visualisasi.';
    } finally {
      loading = false;
    }
  }

  $effect(() => {
    const period = $selectedPeriod;
    const faskes = filterFaskes;
    const wilayah = filterWilayah;
    if (period) void load();
  });
</script>

<PageHeader
  title="Visualisasi Data"
  description="Chart shadcn/LayerChart dari nilai IKU/SPM yang sudah dihitung. Angka kosong ditampilkan sebagai — atau tidak digambar, bukan nol."
/>

<Card class="mb-4">
  <div class="border-b-app bg-muted px-4 py-3">
    <div class="nb-kicker">Filter visualisasi</div>
    <div class="mt-2">
      <PeriodFilter bind:value={$selectedPeriod} />
    </div>
  </div>
  <CardContent class="grid gap-3 md:grid-cols-2">
    <div>
      <div class="nb-label">Faskes</div>
      <Select bind:value={filterFaskes} options={[{ value: '', label: 'Semua faskes' }, ...faskesOptions]} disabled={Boolean(filterWilayah)} />
    </div>
    <div>
      <div class="nb-label">Wilayah</div>
      <Select bind:value={filterWilayah} options={[{ value: '', label: 'Semua wilayah' }, ...wilayahOptions]} disabled={Boolean(filterFaskes)} />
    </div>
  </CardContent>
</Card>

{#if error}
  <div class="mb-4 rounded border-app bg-destructive p-3 font-mono text-xs font-bold">{error}</div>
{/if}

{#if loading}
  <Card><div class="flex justify-center py-16"><Spinner label="Menyiapkan visualisasi…" /></div></Card>
{:else}
  <div class="space-y-4">
    <Card>
      <div class="flex flex-wrap items-center justify-between gap-2 border-b-app bg-primary px-4 py-3">
        <div>
          <div class="nb-kicker">Perbandingan</div>
          <h2 class="mt-1 text-xl">IKU antar puskesmas</h2>
        </div>
        <Badge tone="info">SVG · satuan persen</Badge>
      </div>
      <CardContent>
        {#if chart && chart.series.length > 0}
          <MultiBarChart faskes={chart.faskes} series={chart.series} height={360} />
        {:else}
          <EmptyState title="Belum ada chart" description="Belum ada nilai IKU final untuk periode ini." />
        {/if}
      </CardContent>
    </Card>

    <Card>
      <div class="flex flex-wrap items-center justify-between gap-2 border-b-app bg-secondary px-4 py-3">
        <div>
          <div class="nb-kicker">Peringkat indikator</div>
          <h2 class="mt-1 text-xl">Nilai terbesar pada periode ini</h2>
        </div>
        <Badge tone="neutral">{bars.length} indikator</Badge>
      </div>
      <CardContent>
        {#if bars.length === 0}
          <EmptyState title="Belum ada nilai" description="Nilai akan muncul setelah data final dihitung." />
        {:else}
          <Chart.Container config={rankingConfig} class="w-full" style="height:300px">
            <BarChart
              data={rankingData}
              x="label"
              axis
              grid
              legend={false}
              bandPadding={0.2}
              series={rankingSeries}
            >
              {#snippet tooltip({ context })}
                <Chart.Tooltip {context} labelKey="label" />
              {/snippet}
            </BarChart>
          </Chart.Container>
          <div class="mt-2 font-mono text-[9px] text-muted-foreground">
            {bars.length} indikator dengan nilai terbesar. Status target ada pada tabel pendukung di bawah.
          </div>
        {/if}
      </CardContent>
    </Card>

    <Card>
      <div class="flex flex-wrap items-center justify-between gap-2 border-b-app bg-primary px-4 py-3">
        <div>
          <div class="nb-kicker">Tren bulanan</div>
          <h2 class="mt-1 text-xl">Satu indikator</h2>
        </div>
        <div class="min-w-[260px]">
          <Select bind:value={trendKode} options={trendOptions} placeholder="Pilih indikator" />
        </div>
      </div>
      <CardContent>
        {#if !trendRow}
          <EmptyState title="Belum ada data tren" description="Laporan bulanan belum memiliki baris untuk filter ini." />
        {:else}
          <div class="mb-2 font-mono text-[10px] font-bold">{trendRow.kode} · {trendRow.indikator}</div>
          <Chart.Container config={trendConfig} class="w-full" style="height:280px">
            <BarChart
              data={trendData}
              x="bulan"
              axis
              grid
              legend={false}
              bandPadding={0.25}
              series={trendSeries}
            >
              {#snippet tooltip({ context })}
                <Chart.Tooltip {context} labelKey="bulan" />
              {/snippet}
            </BarChart>
          </Chart.Container>
          <div class="mt-2 font-mono text-[9px] text-muted-foreground">
            Batang kosong berarti belum ada data, bukan nol. Nilai adalah numerator bulanan; status target mengikuti laporan bulanan.
          </div>
        {/if}
      </CardContent>
    </Card>

    <Card>
      <div class="border-b-app bg-card px-4 py-3">
        <div class="nb-kicker">Tabel pendukung</div>
        <h2 class="mt-1 text-xl">Nilai dan status</h2>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full min-w-[760px] font-mono text-[10px]">
          <thead class="bg-muted">
            <tr>
              <th class="border-b-app px-2 py-1 text-left">Kode</th>
              <th class="border-b-app px-2 py-1 text-left">Indikator</th>
              <th class="border-b-app px-2 py-1 text-right">Nilai</th>
              <th class="border-b-app px-2 py-1 text-right">Target</th>
              <th class="border-b-app px-2 py-1 text-left">Status</th>
              <th class="border-b-app px-2 py-1 text-left">Satuan</th>
            </tr>
          </thead>
          <tbody>
            {#each category?.items ?? [] as item, index (`${item.kode}|${item.category_kode ?? ''}|${index}`)}
              <tr class="border-b-app-subtle">
                <td class="px-2 py-1 font-bold">{item.kode}</td>
                <td class="px-2 py-1">{item.indikator}</td>
                <td class="px-2 py-1 text-right">{item.value === null || item.value === undefined ? '—' : formatNumber(item.value, 2)}</td>
                <td class="px-2 py-1 text-right">{formatNumber(item.target, 2)}</td>
                <td class="px-2 py-1">{item.display_status}</td>
                <td class="px-2 py-1">{item.satuan ?? '—'}</td>
              </tr>
            {:else}
              <tr><td colspan="6" class="px-2 py-4 text-center text-muted-foreground">Tidak ada data.</td></tr>
            {/each}
          </tbody>
        </table>
      </div>
    </Card>
  </div>
{/if}
