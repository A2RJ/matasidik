<script lang="ts">
  import { api } from '$lib/api/client';
  import { bootstrap, currentActor, periods, selectedPeriod } from '$lib/stores/session';
  import PageHeader from '$lib/components/ui/page-header.svelte';
  import Card from '$lib/components/ui/card/card.svelte';
  import CardContent from '$lib/components/ui/card/card-content.svelte';
  import Button from '$lib/components/ui/button/button.svelte';
  import Badge from '$lib/components/ui/badge.svelte';
  import Input from '$lib/components/ui/input.svelte';
  import Textarea from '$lib/components/ui/textarea.svelte';
  import EmptyState from '$lib/components/ui/empty-state.svelte';
  import Spinner from '$lib/components/ui/spinner.svelte';
  import { formatNumber } from '$lib/utils';
  import type { CapaianTahunan, Indicator } from '$lib/types';
  import { CheckCircle2, Save } from '@lucide/svelte';

  let year = $state(new Date().getFullYear());
  let rows = $state<CapaianTahunan[]>([]);
  let loading = $state(true);
  let saving = $state('');
  let error = $state('');
  let message = $state('');
  let drafts = $state<Record<string, { nilai: string; catatan: string }>>({});

  let annualIndicators = $derived(
    ($bootstrap?.indicators ?? []).filter(
      (indicator) => indicator.frekuensi === 'tahunan' || indicator.sifat_input === 'kabupaten'
    )
  );
  let canInput = $derived(
    $currentActor && ['dinas_verifier', 'kabid', 'sekretaris', 'admin'].includes($currentActor.role)
  );
  let yearOptions = $derived(
    [...new Set($periods.map((period) => period.tahun))].sort((a, b) => b - a).map((value) => ({
      value: String(value),
      label: String(value)
    }))
  );
  let existingByIndicator = $derived.by(() => {
    const map = new Map<string, CapaianTahunan>();
    for (const row of rows) {
      if (row.indikator_id) map.set(row.indikator_id, row);
    }
    for (const indicator of annualIndicators) {
      if (indicator.primary_label_id) {
        const byLabel = rows.find((row) => row.label_id === indicator.primary_label_id);
        if (byLabel && !map.has(indicator.id)) map.set(indicator.id, byLabel);
      }
    }
    return map;
  });

  function syncDrafts() {
    const next: Record<string, { nilai: string; catatan: string }> = {};
    for (const indicator of annualIndicators) {
      const existing = existingByIndicator.get(indicator.id);
      next[indicator.id] = {
        nilai: existing ? String(existing.nilai) : '',
        catatan: existing?.catatan ?? ''
      };
    }
    drafts = next;
  }

  async function load() {
    loading = true;
    error = '';
    message = '';
    try {
      rows = (await api.capaianTahunan(year)) ?? [];
      syncDrafts();
    } catch (err) {
      error = err instanceof Error ? err.message : 'Gagal memuat capaian tahunan.';
      if (Object.keys(drafts).length === 0) syncDrafts();
    } finally {
      loading = false;
    }
  }

  async function save(indicator: Indicator) {
    if (!canInput) {
      error = 'Hanya Dinas/Admin yang boleh mengisi capaian tahunan.';
      return;
    }
    const draft = drafts[indicator.id];
    const nilai = Number(draft?.nilai);
    if (!draft?.nilai || !Number.isFinite(nilai) || nilai < 0) {
      error = `Nilai ${indicator.kode} wajib diisi dan tidak boleh negatif.`;
      return;
    }
    saving = indicator.id;
    error = '';
    message = '';
    try {
      const existing = existingByIndicator.get(indicator.id);
      if (existing) {
        await api.updateCapaianTahunan(existing.id, {
          nilai,
          catatan: draft.catatan,
          tahun: year
        });
      } else {
        await api.createCapaianTahunan({
          indikator_id: indicator.id,
          tahun: year,
          nilai,
          catatan: draft.catatan,
          scope_type: 'KABUPATEN'
        });
      }
      message = `Capaian ${indicator.kode} tahun ${year} tersimpan dan tercatat di audit.`;
      await load();
    } catch (err) {
      error = err instanceof Error ? err.message : 'Gagal menyimpan capaian tahunan.';
    } finally {
      saving = '';
    }
  }

  $effect(() => {
    const indicators = annualIndicators;
    if (loading) return;
    if (indicators.some((indicator) => !drafts[indicator.id])) syncDrafts();
  });

  $effect(() => {
    const activeYear = year;
    if (activeYear) void load();
  });

  $effect(() => {
    const period = $periods.find((item) => item.id === $selectedPeriod);
    if (period && period.tahun !== year) year = period.tahun;
  });
</script>

<PageHeader
  title="Input Tahunan"
  description="Indikator tahunan seperti UHH diisi sekali per tahun oleh Dinas/Admin. Nilai disimpan di server, masuk audit, dan tidak lewat template upload desa/kecamatan."
/>

{#if !canInput}
  <div class="mb-4 rounded border-app bg-warning p-3 font-mono text-xs font-bold">
    Hanya Dinas/Admin yang boleh membuka dan mengisi form tahunan.
  </div>
{/if}

<Card class="mb-4">
  <CardContent class="grid gap-3 md:grid-cols-2">
    <div>
      <div class="nb-label">Tahun</div>
      <select class="nb-select" value={String(year)} onchange={(event) => (year = Number((event.currentTarget as HTMLSelectElement).value))}>
        {#each yearOptions as option (option.value)}
          <option value={option.value}>{option.label}</option>
        {/each}
      </select>
    </div>
    <div class="flex items-end justify-end">
      <Badge tone="info">{annualIndicators.length} indikator tahunan</Badge>
    </div>
  </CardContent>
</Card>

{#if message}<div class="mb-4 rounded border-app bg-success p-3 font-mono text-xs font-bold">{message}</div>{/if}
{#if error}<div class="mb-4 rounded border-app bg-destructive p-3 font-mono text-xs font-bold">{error}</div>{/if}

<Card>
  <div class="border-b-app bg-secondary px-4 py-3">
    <div class="nb-kicker">Capaian {year}</div>
    <h2 class="mt-1 text-xl">Satu nilai per indikator/tahun</h2>
  </div>
  {#if loading}
    <div class="flex justify-center py-12"><Spinner label="Memuat capaian tahunan…" /></div>
  {:else if annualIndicators.length === 0}
    <div class="p-4"><EmptyState title="Tidak ada indikator tahunan" description="Master belum menandai indikator frekuensi tahunan atau input kabupaten." /></div>
  {:else}
    <div class="divide-y-2 divide-black">
      {#each annualIndicators as indicator (indicator.id)}
        {@const existing = existingByIndicator.get(indicator.id)}
        {#if drafts[indicator.id]}
          <div class="grid gap-3 p-4 md:grid-cols-[280px_1fr_140px]">
            <div>
              <div class="font-mono text-[10px] font-bold">{indicator.kode}</div>
              <div class="font-semibold">{indicator.nama}</div>
              <div class="mt-1 flex flex-wrap gap-1">
                <Badge tone="neutral">{indicator.tipe_nilai}</Badge>
                <Badge tone="neutral">{indicator.satuan || 'tanpa satuan'}</Badge>
                {#if existing}<Badge tone="success">sudah ada</Badge>{/if}
              </div>
              {#if existing}
                <div class="mt-2 font-mono text-[9px] text-muted-foreground">
                  Diperbarui {existing.updated_at}{existing.updated_by_nama ? ` · ${existing.updated_by_nama}` : ''}
                </div>
              {/if}
            </div>
            <div class="grid gap-2 md:grid-cols-[160px_1fr]">
              <div>
                <div class="nb-label">Nilai</div>
                <Input type="number" min="0" step="any" bind:value={drafts[indicator.id].nilai} disabled={!canInput} />
              </div>
              <div>
                <div class="nb-label">Catatan</div>
                <Textarea bind:value={drafts[indicator.id].catatan} rows={2} disabled={!canInput} placeholder="Sumber, tanggal, atau keterangan" />
              </div>
            </div>
            <div class="flex items-end justify-end">
              <Button variant="success" onclick={() => save(indicator)} disabled={!canInput || saving === indicator.id}>
                {#if saving === indicator.id}<Spinner label="Menyimpan…" />{:else if existing}<CheckCircle2 size={14} /> Perbarui{:else}<Save size={14} /> Simpan{/if}
              </Button>
            </div>
          </div>
        {:else}
          <div class="p-4 font-mono text-[10px] text-muted-foreground">Menyiapkan form {indicator.kode}…</div>
        {/if}
      {/each}
    </div>
    <div class="border-t-app bg-card px-4 py-2 font-mono text-[10px] text-muted-foreground">
      Nilai yang sudah ada akan diperbarui (upsert), bukan diduplikasi. Setiap perubahan dicatat pada jejak audit.
      Total aktual: {formatNumber(rows.reduce((sum, row) => sum + (row.indikator_id ? row.nilai : 0), 0), 2)}.
    </div>
  {/if}
</Card>
