<script lang="ts">
  import { periods } from '$lib/stores/session';

  let {
    value = $bindable('')
  }: {
    value?: string;
  } = $props();

  const monthNames = [
    'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
    'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
  ];

  let mode = $state('annual');
  let year = $state(String(new Date().getFullYear()));
  let month = $state('1');
  let lastApplied = '';

  const years = $derived([...new Set($periods.map((period) => period.tahun))].sort((a, b) => b - a));
  const availableMonths = $derived(
    [...new Set($periods.filter((period) => period.tahun === Number(year) && period.bulan > 0).map((period) => period.bulan))].sort((a, b) => a - b)
  );

  $effect(() => {
    const period = $periods.find((item) => item.id === value);
    if (!period || period.id === lastApplied) return;
    mode = period.bulan === 0 ? 'annual' : 'monthly';
    year = String(period.tahun);
    month = String(period.bulan || 1);
    lastApplied = period.id;
  });

  function apply(nextMode = mode, nextYear = year, nextMonth = month) {
    const period = $periods.find(
      (item) =>
        item.tahun === Number(nextYear) &&
        (nextMode === 'annual' ? item.bulan === 0 : item.bulan === Number(nextMonth))
    );
    if (period) {
      lastApplied = period.id;
      value = period.id;
    }
  }

  function onMode() {
    apply(mode, year, month);
  }

  function onYear() {
    const nextMonths = $periods
      .filter((period) => period.tahun === Number(year) && period.bulan > 0)
      .map((period) => period.bulan)
      .sort((a, b) => a - b);
    if (!nextMonths.map(String).includes(month)) month = String(nextMonths[0] ?? 1);
    apply(mode, year, month);
  }

  function onMonth() {
    apply(mode, year, month);
  }
</script>

<div class="grid gap-2 sm:grid-cols-[10rem_8rem_10rem]">
  <div>
    <label class="nb-label" for="period-mode">Jenis periode</label>
    <select id="period-mode" class="nb-select" bind:value={mode} onchange={onMode}>
      <option value="monthly">Bulanan</option>
      <option value="annual">Tahunan</option>
    </select>
  </div>
  <div>
    <label class="nb-label" for="period-year">Tahun</label>
    <select id="period-year" class="nb-select" bind:value={year} onchange={onYear}>
      {#each years as option (option)}
        <option value={String(option)}>{option}</option>
      {/each}
    </select>
  </div>
  {#if mode === 'monthly'}
    <div>
      <label class="nb-label" for="period-month">Bulan</label>
      <select id="period-month" class="nb-select" bind:value={month} onchange={onMonth}>
        {#each availableMonths as option (option)}
          <option value={String(option)}>{monthNames[option - 1]}</option>
        {/each}
      </select>
    </div>
  {:else}
    <div class="flex items-end">
      <div class="w-full rounded border-app-subtle bg-muted px-3 py-2 font-mono text-[10px] text-muted-foreground">
        Total setahun
      </div>
    </div>
  {/if}
</div>
