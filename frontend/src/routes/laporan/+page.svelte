<script lang="ts">
  import { api } from '$lib/api/client';
  import { bootstrap, currentActor, periods, selectedPeriod } from '$lib/stores/session';
  import PageHeader from '$lib/components/ui/page-header.svelte';
  import Card from '$lib/components/ui/card/card.svelte';
  import CardContent from '$lib/components/ui/card/card-content.svelte';
  import Select from '$lib/components/ui/select.svelte';
  import Button from '$lib/components/ui/button/button.svelte';
  import Badge from '$lib/components/ui/badge.svelte';
  import DataTable from '$lib/components/ui/data-table.svelte';
  import EmptyState from '$lib/components/ui/empty-state.svelte';
  import Spinner from '$lib/components/ui/spinner.svelte';
  import StatusBadge from '$lib/components/ui/status-badge.svelte';
  import { formatNumber } from '$lib/utils';
  import type { MonthlySPMReport, MonthlySPMRow } from '$lib/types';
  import { FileSpreadsheet, FileText, RefreshCw } from '@lucide/svelte';

  const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
  let report = $state<MonthlySPMReport | null>(null);
  let loading = $state(true);
  let error = $state('');
  let exporting = $state('');
  let filterFaskes = $state('');
  let filterWilayah = $state('');

  let yearOptions = $derived(
    [...new Set($periods.map((period) => period.tahun))].sort((a, b) => b - a).map((year) => ({
      value: String(year),
      label: String(year)
    }))
  );
  let year = $derived(Number($periods.find((period) => period.id === $selectedPeriod)?.tahun ?? new Date().getFullYear()));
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
  let isFaskesScoped = $derived(
    $currentActor?.role === 'pkm_operator' || $currentActor?.role === 'pkm_pj' || $currentActor?.role === 'pkm_approver'
  );
  let canExport = $derived(
    $currentActor && ['pimpinan', 'kabid', 'sekretaris', 'dinas_verifier', 'admin'].includes($currentActor.role)
  );
  let columns = $derived([
    { key: 'kode', label: 'No', width: '64px' },
    { key: 'indikator', label: 'Indikator', width: '30%' },
    { key: 'target_tahunan', label: `Target ${year}`, class: 'text-right', width: '110px' },
    { key: 'target_bulanan', label: 'Target Bulanan', class: 'text-right', width: '110px' },
    ...monthNames.flatMap((name, index) => [
      { key: `m${index + 1}`, label: name, class: 'text-right', width: '68px' },
      { key: `s${index + 1}`, label: 'Status', width: '116px' }
    ]),
    ...['TW1', 'TW2', 'TW3', 'TW4'].map((label, index) => ({
      key: `q${index + 1}`, label, class: 'text-right', width: '76px'
    })),
    { key: 'total', label: 'Total', class: 'text-right', width: '90px' }
  ]);
  let filledMonths = $derived(
    report?.rows.reduce((sum, row) => sum + row.months.filter((cell) => cell.status !== 'NO_DATA').length, 0) ?? 0
  );

  async function load() {
    if (!year) return;
    loading = true;
    error = '';
    try {
      report = await api.spmMonthly(year, {
        scope_type: filterWilayah ? scopeType : undefined,
        scope_id: filterWilayah ? scopeID : undefined,
        faskes_id: filterWilayah ? undefined : filterFaskes || undefined
      });
    } catch (err) {
      error = err instanceof Error ? err.message : 'Gagal memuat laporan.';
    } finally {
      loading = false;
    }
  }

  async function exportReport(format: 'xlsx' | 'pdf') {
    exporting = format;
    error = '';
    try {
      const result = await api.spmMonthlyExport(year, format, {
        scope_type: filterWilayah ? scopeType : undefined,
        scope_id: filterWilayah ? scopeID : undefined,
        faskes_id: filterWilayah ? undefined : filterFaskes || undefined
      });
      const url = URL.createObjectURL(result.blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = result.filename;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Export gagal.';
    } finally {
      exporting = '';
    }
  }

  function total(row: MonthlySPMRow): number {
    return row.months.reduce((sum, cell) => sum + (cell.numerator ?? 0), 0);
  }

  function quarter(row: MonthlySPMRow, index: number): number | null {
    const cells = row.months.slice(index * 3, index * 3 + 3);
    if (cells.length === 0 || cells.every((cell) => cell.status === 'NO_DATA')) return null;
    return cells.reduce((sum, cell) => sum + (cell.numerator ?? 0), 0);
  }

  function changeYear(event: Event) {
    const value = Number((event.currentTarget as HTMLSelectElement).value);
    $selectedPeriod =
      $periods.find((period) => period.tahun === value && period.bulan === 0)?.id ??
      $periods.find((period) => period.tahun === value)?.id ??
      $selectedPeriod;
  }

  $effect(() => {
    const activeYear = year;
    const faskes = filterFaskes;
    const wilayah = filterWilayah;
    if (activeYear) void load();
  });
</script>

<PageHeader
  title="Laporan Bulanan SPM"
  description="Matriks target dan realisasi bulanan dari data final. Filter mengubah tampilan, bukan data; ekspor mengikuti filter aktif."
/>

<Card class="mb-4">
  <CardContent class="grid gap-3 md:grid-cols-4">
    <div>
      <div class="nb-label">Tahun</div>
      <select class="nb-select" value={String(year)} onchange={changeYear}>
        {#each yearOptions as option (option.value)}
          <option value={option.value}>{option.label}</option>
        {/each}
      </select>
    </div>
    <div>
      <div class="nb-label">Faskes</div>
      <Select bind:value={filterFaskes} options={[{ value: '', label: 'Semua faskes' }, ...faskesOptions]} disabled={Boolean(filterWilayah)} />
    </div>
    <div>
      <div class="nb-label">Wilayah</div>
      <Select bind:value={filterWilayah} options={[{ value: '', label: 'Semua wilayah' }, ...wilayahOptions]} disabled={Boolean(filterFaskes)} />
    </div>
    <div class="flex items-end gap-2">
      <Button variant="outline" onclick={load} disabled={loading}><RefreshCw size={14} /> Muat</Button>
      {#if canExport}
        <Button variant="outline" onclick={() => exportReport('xlsx')} disabled={Boolean(exporting)}>
          <FileSpreadsheet size={14} /> XLSX
        </Button>
        <Button variant="outline" onclick={() => exportReport('pdf')} disabled={Boolean(exporting)}>
          <FileText size={14} /> PDF
        </Button>
      {/if}
    </div>
  </CardContent>
</Card>

{#if error}
  <div class="mb-4 rounded border-app bg-destructive p-3 font-mono text-xs font-bold">{error}</div>
{/if}

<Card>
  <div class="flex flex-wrap items-center justify-between gap-2 border-b-app bg-secondary px-4 py-3">
    <div>
      <div class="nb-kicker">Matriks {year}</div>
      <h2 class="mt-1 text-xl">Realisasi per bulan</h2>
    </div>
    <div class="flex flex-wrap gap-2">
      <Badge tone="info">{report?.rows.length ?? 0} indikator</Badge>
      <Badge tone="neutral">{filledMonths} sel terisi</Badge>
      <Badge tone="neutral">{report?.scope_type ?? 'KABUPATEN'}</Badge>
    </div>
  </div>
  {#if loading}
    <div class="flex justify-center py-12"><Spinner label="Memuat laporan…" /></div>
  {:else if !report || report.rows.length === 0}
    <div class="p-4"><EmptyState title="Laporan kosong" description="Belum ada data final untuk tahun dan filter ini." /></div>
  {:else}
    <DataTable columns={columns} rows={report.rows} minWidth="2700px" nowrap>
      {#snippet cell(row: MonthlySPMRow, key)}
        {#if key === 'kode'}
          <span class="font-bold">{row.kode}</span>
        {:else if key === 'indikator'}
          <span class="font-semibold">{row.indikator}</span>
        {:else if key === 'target_tahunan'}
          {formatNumber(row.target_tahunan, 0)}
        {:else if key === 'target_bulanan'}
          {formatNumber(row.target_bulanan, 2)}
        {:else if key.startsWith('m')}
          {@const index = Number(key.slice(1)) - 1}
          {row.months[index]?.status === 'NO_DATA' ? '—' : formatNumber(row.months[index]?.numerator, 0)}
        {:else if key.startsWith('s')}
          {@const index = Number(key.slice(1)) - 1}
          <StatusBadge kind="display" value={row.months[index]?.status ?? 'NO_DATA'} />
        {:else if key.startsWith('q')}
          {@const index = Number(key.slice(1)) - 1}
          {quarter(row, index) === null ? '—' : formatNumber(quarter(row, index), 0)}
        {:else if key === 'total'}
          <span class="font-bold">{formatNumber(total(row), 0)}</span>
        {/if}
      {/snippet}
    </DataTable>
    <div class="flex flex-wrap items-center justify-between gap-2 border-t-app bg-card px-4 py-2 font-mono text-[10px] text-muted-foreground">
      <span>Total adalah penjumlahan numerator bulanan pada filter ini, bukan rata-rata persentase.</span>
      <span>Status: {report.scope_type}{report.scope_id ? ` · ${report.scope_id}` : ''}</span>
    </div>
  {/if}
</Card>
