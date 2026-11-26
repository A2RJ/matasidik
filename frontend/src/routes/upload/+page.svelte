<script lang="ts">
  import { api, ApiError } from '$lib/api/client';
  import { bootstrap, currentActor } from '$lib/stores/session';
  import PageHeader from '$lib/components/ui/page-header.svelte';
  import Card from '$lib/components/ui/card/card.svelte';
  import CardContent from '$lib/components/ui/card/card-content.svelte';
  import Button from '$lib/components/ui/button/button.svelte';
  import Badge from '$lib/components/ui/badge.svelte';
  import Select from '$lib/components/ui/select.svelte';
  import EmptyState from '$lib/components/ui/empty-state.svelte';
  import Spinner from '$lib/components/ui/spinner.svelte';
  import PreviewChart from '$lib/components/upload/preview-chart.svelte';
  import { PAGE_COPY } from '$lib/constants/labels';
  import { formatNumber } from '$lib/utils';
  import { MONTH_NAMES, readTemplatePreview, type PreviewRow, type TemplatePreview } from '$lib/upload/template-preview';
  import type { Job, Submission } from '$lib/types';
  import { UploadCloud, FileSpreadsheet, CheckCircle2, AlertTriangle, ArrowRight, Eye, RotateCcw } from '@lucide/svelte';

  let file = $state<File | null>(null);
  let faskesId = $state('');
  let preview = $state<TemplatePreview | null>(null);
  let previewing = $state(false);
  let committing = $state(false);
  let error = $state('');
  let message = $state('');
  let job = $state<Job | null>(null);
  let committed = $state<Submission | null>(null);
  let filterMonth = $state('all');
  let serverErrors = $state<Array<{ row_no?: number; message?: string; scope_code?: string }>>([]);

  let allowedRole = $derived(
    $currentActor && ['pkm_operator', 'pkm_pj', 'admin'].includes($currentActor.role)
  );
  let canChooseFaskes = $derived($currentActor?.role === 'admin');
  let faskesOptions = $derived(($bootstrap?.faskes ?? []).map((f) => ({ value: f.id, label: f.nama })));
  let currentFaskesNama = $derived(
    faskesOptions.find((option) => option.value === faskesId)?.label ?? 'Faskes akun'
  );
  let monthOptions = $derived.by(() => {
    const months = new Set((preview?.rows ?? []).map((row) => row.month).filter((month) => month > 0));
    return [
      { value: 'all', label: 'Semua bulan' },
      ...[...months].sort((a, b) => a - b).map((month) => ({ value: String(month), label: MONTH_NAMES[month - 1] }))
    ];
  });
  let filteredRows = $derived(
    (preview?.rows ?? []).filter((row) => filterMonth === 'all' || String(row.month) === filterMonth)
  );
  let invalidRows = $derived((preview?.rows ?? []).filter((row) => row.classification !== 'MATCHED'));
  let canCommit = $derived(Boolean(preview?.valid && file && faskesId && !committing && !committed));
  let yearPeriodMissing = $derived(
    preview ? !($bootstrap?.periods ?? []).some((period) => period.tahun === preview?.year && period.bulan === 0) : false
  );

  $effect(() => {
    if (!faskesId && $currentActor?.faskes_id) faskesId = $currentActor.faskes_id;
  });

  function onFileChange(event: Event) {
    const input = event.currentTarget as HTMLInputElement;
    file = input.files?.[0] ?? null;
    preview = null;
    committed = null;
    message = '';
    error = '';
    serverErrors = [];
    job = null;
    filterMonth = 'all';
  }

  async function buildPreview() {
    if (!file) {
      error = 'Pilih berkas template terlebih dahulu.';
      return;
    }
    if (!$bootstrap) {
      error = 'Master data belum termuat. Muat ulang halaman.';
      return;
    }
    previewing = true;
    error = '';
    message = '';
    committed = null;
    job = null;
    serverErrors = [];
    try {
      preview = await readTemplatePreview(file, {
        indicators: $bootstrap.indicators,
        labels: $bootstrap.labels,
        wilayah: $bootstrap.wilayah,
        periods: $bootstrap.periods
      });
      filterMonth = 'all';
      if (preview.valid) {
        message = `Pratinjau selesai: ${preview.rows.length} baris, ${preview.groups.length} grup IKU/tahun. Belum ada data yang disimpan.`;
      } else {
        error = `Pratinjau menemukan ${preview.errors} baris yang perlu diperbaiki. Perbaiki file lalu baca ulang.`;
      }
    } catch (err) {
      preview = null;
      error = err instanceof Error ? err.message : 'Gagal membaca template.';
    } finally {
      previewing = false;
    }
  }

  async function pollJob(jobId: string) {
    for (let i = 0; i < 120; i++) {
      const result = await api.job(jobId);
      job = result;
      if (result.status === 'done') return result;
      if (result.status === 'failed' || result.status === 'dead') {
        throw new Error(result.last_error ?? 'Proses berkas gagal.');
      }
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
    throw new Error('Proses berkas belum selesai setelah 2 menit.');
  }

  async function commit() {
    if (!file || !preview) {
      error = 'Baca pratinjau terlebih dahulu.';
      return;
    }
    if (!preview.valid) {
      error = 'Perbaiki semua baris error sebelum menyimpan.';
      return;
    }
    if (!faskesId) {
      error = 'Pilih faskes pengunggah.';
      return;
    }
    committing = true;
    error = '';
    message = '';
    serverErrors = [];
    try {
      const form = new FormData();
      form.set('file', file);
      form.set('periode', String(preview.year));
      form.set('faskes_id', faskesId);
      form.set('preview_hash', preview.fileHash);
      const result = await api.upload(form, crypto.randomUUID());
      if (result.job) await pollJob(result.job.id);
      const detail = await api.submission(result.submission.id);
      committed = detail.submission;
      message = `Berkas ${result.submission.kode} tersimpan dan langsung masuk antrean approval. Data baru tampil di dashboard setelah seluruh approval selesai (FINAL).`;
    } catch (err) {
      if (err instanceof ApiError) {
        error = err.message;
        const rows = err.details?.rows;
        if (Array.isArray(rows)) serverErrors = rows as typeof serverErrors;
      } else {
        error = err instanceof Error ? err.message : 'Simpan gagal.';
      }
    } finally {
      committing = false;
    }
  }

  function resetPreview() {
    file = null;
    preview = null;
    committed = null;
    message = '';
    error = '';
    serverErrors = [];
    job = null;
    filterMonth = 'all';
    const input = document.getElementById('file') as HTMLInputElement | null;
    if (input) input.value = '';
  }

  function rowTone(row: PreviewRow) {
    if (row.classification === 'MATCHED') return 'success';
    if (row.classification === 'INVALID_VALUE' || row.classification === 'DUPLICATE') return 'warning';
    return 'danger';
  }
</script>

<PageHeader title={PAGE_COPY.upload.title} description={PAGE_COPY.upload.description} />

{#if !allowedRole}
  <div class="mb-4 rounded border-app bg-warning p-3 font-mono text-xs font-bold">
    Akun Anda tidak memiliki akses untuk mengunggah data BNBA.
  </div>
{/if}

<div class="grid gap-4" class:xl:grid-cols-[420px_1fr]={!preview}>
  {#if !preview}
  <Card>
    <div class="border-b-app bg-secondary px-4 py-3">
      <div class="nb-kicker">Langkah 1</div>
      <h2 class="mt-1 text-xl">Pilih berkas & faskes</h2>
    </div>
    <CardContent class="space-y-4">
      <div>
        <label class="nb-label" for="file">Berkas template final (.xlsx)</label>
        <input
          id="file"
          type="file"
          accept=".xlsx"
          onchange={onFileChange}
          class="block w-full rounded border-app bg-surface p-3 font-mono text-xs file:mr-3 file:border-[length:var(--app-border-width)] file:border-[color:var(--app-border)] file:bg-primary file:px-3 file:py-1 file:font-mono file:text-[10px] file:font-bold file:uppercase"
        />
        {#if file}
          <div class="mt-2 flex items-center gap-2 rounded border-app bg-muted px-2 py-1 font-mono text-[10px]">
            <FileSpreadsheet size={14} /> {file.name} · {formatNumber(file.size / 1024, 1)} KB
          </div>
        {/if}
      </div>
      <div>
        <label class="nb-label" for="faskes">Faskes pengunggah</label>
        {#if canChooseFaskes}
          <Select id="faskes" bind:value={faskesId} options={faskesOptions} placeholder="Pilih faskes" />
        {:else}
          <div class="rounded border-app bg-muted px-3 py-2 font-mono text-xs font-bold">{currentFaskesNama}</div>
        {/if}
      </div>
      <Button class="w-full" size="lg" onclick={buildPreview} disabled={previewing || !file || !allowedRole}>
        {#if previewing}<Spinner label="Membaca pratinjau…" />{:else}<Eye size={16} /> Baca & pratinjau{/if}
      </Button>
      {#if preview}
        <Button class="w-full" variant="outline" onclick={buildPreview} disabled={previewing}>
          <RotateCcw size={14} /> Baca ulang file
        </Button>
      {/if}
      <a href="/templates/template-upload-final.xlsx" download class="block text-center font-mono text-[10px] font-bold underline">
        Unduh template upload final
      </a>
      <p class="text-center font-mono text-[10px] text-muted-foreground">
        16 kolom; <code>PERIODE</code> bulanan <code>MM/YYYY</code>; scope desa/kecamatan.
        Pratinjau berjalan di browser dan belum menyimpan data. Simpan hanya jika seluruh baris valid.
      </p>
      {#if message}<div class="rounded border-app bg-success p-2 font-mono text-[10px] font-bold">{message}</div>{/if}
      {#if error}<div class="rounded border-app bg-destructive p-2 font-mono text-[10px] font-bold">{error}</div>{/if}
      {#if yearPeriodMissing}
        <div class="rounded border-app bg-warning p-2 font-mono text-[10px] font-bold">
          Periode tahunan untuk berkas ini belum tersedia. Hubungi admin sebelum menyimpan.
        </div>
      {/if}
    </CardContent>
  </Card>
  {/if}

  <div class="space-y-4">
    {#if !preview}
      <Card>
        <CardContent>
          <EmptyState title="Belum ada pratinjau" description="Pilih file template final lalu klik Baca & pratinjau. Semua baris, grup IKU, error, dan chart akan tampil di sini tanpa menulis database." />
        </CardContent>
      </Card>
    {:else}
      <Card>
        <div class="flex flex-wrap items-center justify-between gap-3 border-b-app bg-primary px-4 py-3">
          <div>
            <div class="nb-kicker">Langkah 2 · Pratinjau browser</div>
            <h2 class="mt-1 text-xl">{preview.fileName}</h2>
            <div class="mt-1 font-mono text-[10px]">
              Tahun {preview.year} · template {preview.templateVersion || 'tanpa versi'} · hash {preview.fileHash.slice(0, 12)}…
            </div>
          </div>
          <div class="flex flex-wrap gap-2">
            <Badge tone="info">{preview.rows.length} baris</Badge>
            <Badge tone={preview.valid ? 'success' : 'danger'}>{preview.valid ? 'valid' : `${preview.errors} error`}</Badge>
            <Badge tone="neutral">{preview.groups.length} IKU</Badge>
          </div>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-2 border-b-app bg-card px-4 py-2">
          <div class="flex flex-wrap items-center gap-2 font-mono text-[10px] text-muted-foreground">
            {#if canChooseFaskes}
              <div class="min-w-56">
                <Select bind:value={faskesId} options={faskesOptions} placeholder="Pilih faskes" />
              </div>
            {:else}
              <span>{currentFaskesNama}</span>
            {/if}
            <span>· tahun {preview.year}</span>
          </div>
          <div class="flex flex-wrap gap-2">
            <Button size="sm" variant="outline" onclick={resetPreview}>Ganti file</Button>
            <Button size="sm" variant="outline" onclick={buildPreview} disabled={previewing}>
              <RotateCcw size={13} /> Baca ulang
            </Button>
            <Button size="sm" variant="success" disabled={!canCommit || yearPeriodMissing} onclick={commit}>
              {#if committing}<Spinner label="Menyimpan…" />{:else if committed}<CheckCircle2 size={13} /> Tersimpan{:else}<UploadCloud size={13} /> Simpan & kirim{/if}
            </Button>
          </div>
        </div>
        <CardContent class="space-y-3">
          {#if message}<div class="rounded border-app bg-success p-2 font-mono text-[10px] font-bold">{message}</div>{/if}
          {#if error}<div class="rounded border-app bg-destructive p-2 font-mono text-[10px] font-bold">{error}</div>{/if}
          {#if yearPeriodMissing}
            <div class="rounded border-app bg-warning p-2 font-mono text-[10px] font-bold">
              Periode tahunan untuk berkas ini belum tersedia. Hubungi admin sebelum menyimpan.
            </div>
          {/if}
          {#if preview.warnings.length > 0}
            <div class="rounded border-app bg-warning p-2 font-mono text-[10px]">
              {#each preview.warnings as warning}
                <div>{warning}</div>
              {/each}
            </div>
          {/if}
          {#if serverErrors.length > 0}
            <div class="rounded border-app bg-destructive p-2 font-mono text-[10px]">
              <div class="mb-1 font-bold">Ditolak server:</div>
              {#each serverErrors.slice(0, 20) as row}
                <div>R{row.row_no ?? '?'} · {row.scope_code ?? ''} · {row.message ?? 'tidak valid'}</div>
              {/each}
            </div>
          {/if}
          {#if invalidRows.length > 0}
            <div class="rounded border-app bg-warning p-2 font-mono text-[10px]">
              <div class="mb-1 flex items-center gap-1 font-bold"><AlertTriangle size={12} /> Baris yang perlu diperbaiki</div>
              {#each invalidRows.slice(0, 20) as row}
                <div>R{row.dataNo} (sheet {row.sourceRow}) · {row.indicatorCode || row.indicatorText || '—'} · {row.periodeLabel} · {row.scopeCode || '—'} · {row.message}</div>
              {/each}
              {#if invalidRows.length > 20}<div>… {invalidRows.length - 20} baris lainnya</div>{/if}
            </div>
          {/if}
        </CardContent>
      </Card>

      <Card>
        <div class="flex flex-wrap items-center justify-between gap-2 border-b-app bg-muted px-4 py-3">
          <div>
            <div class="nb-kicker">Agregat</div>
            <h3 class="mt-1 text-lg">Total per IKU/tahun</h3>
          </div>
          <Badge tone="info">RATIO_OF_SUMS · {preview.year}</Badge>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full min-w-[720px] font-mono text-[10px]">
            <thead class="bg-secondary">
              <tr>
                <th class="border-b-app px-2 py-1 text-left">IKU</th>
                <th class="border-b-app px-2 py-1 text-left">Nama</th>
                <th class="border-b-app px-2 py-1 text-right">Baris</th>
                <th class="border-b-app px-2 py-1 text-right">Jumlah</th>
                <th class="border-b-app px-2 py-1 text-right">Pembagi</th>
                <th class="border-b-app px-2 py-1 text-right">Nilai</th>
                <th class="border-b-app px-2 py-1 text-left">Satuan</th>
                <th class="border-b-app px-2 py-1 text-left">Status</th>
              </tr>
            </thead>
            <tbody>
              {#each preview.groups as group (group.key)}
                <tr class="border-b-app-subtle">
                  <td class="px-2 py-1 font-bold">{group.labelKode}</td>
                  <td class="px-2 py-1">{group.labelNama}</td>
                  <td class="px-2 py-1 text-right">{group.rowCount}</td>
                  <td class="px-2 py-1 text-right">{formatNumber(group.numerator, 2)}</td>
                  <td class="px-2 py-1 text-right">{formatNumber(group.denominator, 2)}</td>
                  <td class="px-2 py-1 text-right font-bold">{formatNumber(group.value, 2)}</td>
                  <td class="px-2 py-1">{group.satuan}</td>
                  <td class="px-2 py-1">{group.status}</td>
                </tr>
              {:else}
                <tr><td colspan="8" class="px-2 py-4 text-center text-muted-foreground">Tidak ada grup valid.</td></tr>
              {/each}
            </tbody>
          </table>
        </div>
      </Card>

      <Card>
        <div class="border-b-app bg-card px-4 py-3">
          <div class="nb-kicker">Visualisasi</div>
          <h3 class="mt-1 text-lg">Nilai agregat per IKU</h3>
        </div>
        <CardContent>
          <PreviewChart groups={preview.groups} />
        </CardContent>
      </Card>

      <Card>
        <div class="flex flex-wrap items-center justify-between gap-2 border-b-app bg-card px-4 py-3">
          <div>
            <div class="nb-kicker">Detail</div>
            <h3 class="mt-1 text-lg">Seluruh baris</h3>
          </div>
          <div class="flex items-center gap-2">
            <span class="font-mono text-[10px] text-muted-foreground">Filter tampilan</span>
            <Select bind:value={filterMonth} options={monthOptions} />
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full min-w-[980px] font-mono text-[10px]">
            <thead class="bg-muted">
              <tr>
                <th class="border-b-app px-2 py-1 text-left">No</th>
                <th class="border-b-app px-2 py-1 text-left">Bulan</th>
                <th class="border-b-app px-2 py-1 text-left">IKU</th>
                <th class="border-b-app px-2 py-1 text-left">Indikator</th>
                <th class="border-b-app px-2 py-1 text-left">Kecamatan</th>
                <th class="border-b-app px-2 py-1 text-left">Desa</th>
                <th class="border-b-app px-2 py-1 text-right">Jumlah</th>
                <th class="border-b-app px-2 py-1 text-right">Pembagi</th>
                <th class="border-b-app px-2 py-1 text-right">Nilai</th>
                <th class="border-b-app px-2 py-1 text-left">Status</th>
              </tr>
            </thead>
            <tbody>
              {#each filteredRows as row (row.dataNo)}
                <tr class="border-b-app-subtle" class:bg-destructive={row.classification !== 'MATCHED'}>
                  <td class="px-2 py-1">{row.dataNo}</td>
                  <td class="px-2 py-1">{MONTH_NAMES[row.month - 1] ?? '—'}</td>
                  <td class="px-2 py-1">{row.labelKode ?? '—'}</td>
                  <td class="px-2 py-1">
                    <div class="font-semibold">{row.indicatorNama ?? row.indicatorText ?? '—'}</div>
                    <div class="text-muted-foreground">{row.indicatorCode || '—'}</div>
                  </td>
                  <td class="px-2 py-1">{row.kecamatan || row.scopeNama || '—'}</td>
                  <td class="px-2 py-1">{row.desa || (row.scopeType === 'DESA' ? row.scopeNama : '—')}</td>
                  <td class="px-2 py-1 text-right">{row.numerator === undefined ? '—' : formatNumber(row.numerator, 2)}</td>
                  <td class="px-2 py-1 text-right">{row.denominator === undefined ? '—' : formatNumber(row.denominator, 2)}</td>
                  <td class="px-2 py-1 text-right font-bold">{row.nilai === undefined ? '—' : formatNumber(row.nilai, 2)}</td>
                  <td class="px-2 py-1">
                    <Badge tone={rowTone(row)}>{row.classification === 'MATCHED' ? 'sesuai' : row.classification}</Badge>
                    {#if row.message}<div class="mt-1 text-[9px]">{row.message}</div>{/if}
                  </td>
                </tr>
              {:else}
                <tr><td colspan="10" class="px-2 py-4 text-center text-muted-foreground">Tidak ada baris pada filter ini.</td></tr>
              {/each}
            </tbody>
          </table>
        </div>
      </Card>

      <Card>
        <div class="flex flex-wrap items-center justify-between gap-3 border-t-app bg-card px-4 py-3">
          <div class="max-w-xl font-mono text-[10px] text-muted-foreground">
            Simpan mengirim file dan hash pratinjau ke server. Server memvalidasi ulang seluruh file secara all-or-nothing.
            Jika valid, submission langsung masuk <strong>APPROVE_PKM</strong>; tidak ada draf dan tidak ada auto-approve.
          </div>
          <Button variant="success" disabled={!canCommit || yearPeriodMissing} onclick={commit}>
            {#if committing}
              <Spinner label="Menyimpan…" />
            {:else if committed}
              <CheckCircle2 size={16} /> Tersimpan
            {:else}
              <UploadCloud size={16} /> Simpan & kirim approval <ArrowRight size={14} />
            {/if}
          </Button>
        </div>
        {#if job}
          <div class="border-t-app px-4 py-2 font-mono text-[10px]">
            Proses worker: <strong>{job.status}</strong> · {job.progress_json ?? ''}
          </div>
        {/if}
        {#if committed}
          <div class="border-t-app bg-success px-4 py-3 font-mono text-[10px] font-bold">
            {committed.kode} · {committed.status} · {committed.step}
            <a class="ml-2 underline" href={`/submissions/${committed.id}`}>Buka submission <ArrowRight size={10} class="inline" /></a>
          </div>
        {/if}
      </Card>
    {/if}
  </div>
</div>
