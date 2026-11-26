<script lang="ts">
  import { Check, Monitor, Moon, Palette, Sun } from '@lucide/svelte';
  import { mode, setMode, setTheme, theme, type ThemeId, type ThemeMode } from '$lib/theme';

  let open = $state(false);

  const themeOptions: { value: ThemeId; label: string; description: string; swatches: string[] }[] = [
    {
      value: 'neobrutalism',
      label: 'Neobrutalism',
      description: 'Warna tegas, garis tebal',
      swatches: ['#FFDB33', '#90A8FF', '#FF90E8']
    },
    {
      value: 'astryx',
      label: 'Astryx',
      description: 'Aksi berwarna, mode gelap',
      swatches: ['#0074E2', '#FAE19E', '#198100']
    }
  ];

  const modeOptions: { value: ThemeMode; label: string; icon: typeof Sun }[] = [
    { value: 'light', label: 'Terang', icon: Sun },
    { value: 'dark', label: 'Gelap', icon: Moon },
    { value: 'system', label: 'Perangkat', icon: Monitor }
  ];

  function chooseTheme(value: ThemeId) {
    setTheme(value);
  }

  function chooseMode(value: ThemeMode) {
    setMode(value);
  }

  function onkeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && open) {
      open = false;
    }
  }
</script>

<svelte:window onkeydown={onkeydown} />

<div class="relative" role="group" aria-label="Pengaturan tema">
  <button
    type="button"
    class="app-theme-trigger"
    aria-label="Pilih tema tampilan"
    aria-haspopup="dialog"
    aria-expanded={open}
    title="Tema tampilan"
    onclick={() => (open = !open)}
  >
    <Palette size={16} />
    <span class="app-theme-trigger-label">Tema</span>
  </button>

  <span class="sr-only" role="status" aria-live="polite">
    Tema {$theme === 'astryx' ? 'Astryx' : 'Neobrutalism'}, mode {$mode === 'system'
      ? 'ikut perangkat'
      : $mode === 'dark'
        ? 'gelap'
        : 'terang'}.
  </span>

  {#if open}
    <button
      type="button"
      class="fixed inset-0 z-40 cursor-default bg-transparent"
      aria-label="Tutup pilihan tema"
      onclick={() => (open = false)}
    ></button>

    <div
      class="app-theme-panel absolute right-0 top-full z-50 mt-2 w-72"
      role="dialog"
      aria-label="Tema tampilan"
    >
      <div class="app-theme-panel-head">
        <div>
          <div class="app-theme-panel-title">Tema tampilan</div>
          <p class="app-theme-panel-copy">Pilihan disimpan di perangkat ini.</p>
        </div>
        <Palette size={18} />
      </div>

      <div class="space-y-2 p-3">
        {#each themeOptions as option (option.value)}
          <button
            type="button"
            class="app-theme-option"
            class:app-theme-option-active={$theme === option.value}
            aria-pressed={$theme === option.value}
            onclick={() => chooseTheme(option.value)}
          >
            <span class="app-theme-swatches" aria-hidden="true">
              {#each option.swatches as color (color)}
                <span style={`background:${color}`}></span>
              {/each}
            </span>
            <span class="min-w-0 flex-1 text-left">
              <span class="block text-sm font-medium">{option.label}</span>
              <span class="block text-xs text-muted-foreground">{option.description}</span>
            </span>
            {#if $theme === option.value}
              <Check size={16} class="shrink-0" />
            {/if}
          </button>
        {/each}
      </div>

      {#if $theme === 'astryx'}
        <div class="border-t border-border p-3">
          <div class="app-kicker mb-2">Mode warna</div>
          <div class="grid grid-cols-3 gap-1">
            {#each modeOptions as option (option.value)}
              {@const Icon = option.icon}
              <button
                type="button"
                class="app-theme-mode"
                class:app-theme-mode-active={$mode === option.value}
                aria-pressed={$mode === option.value}
                title={option.value === 'system' ? 'Ikuti perangkat' : option.label}
                onclick={() => chooseMode(option.value)}
              >
                <Icon size={15} />
                <span>{option.label}</span>
              </button>
            {/each}
          </div>
        </div>
      {/if}
    </div>
  {/if}
</div>
